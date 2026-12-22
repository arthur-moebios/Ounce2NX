// zrun <runtime.img> <main.bin> <cheats.txt> <steps> <out-prefix>
// Mock process: the runtime image at RT (its RELR self pointer applied, g_b.dst = the game's base), the game's rtld
// area + main at G (main.bin from G+0x20000). Writes are allowed only in the runtime's last page (the mailbox), the
// main's cave, the page's tail after the main's rodata and the four hook sites; anything else is counted as a violation.
// steps (one per line): on <name>|<name>... (exactly those enabled; '*' all) / keys <hex> / exec <n> /
//   var <hex> <hex>  (runtime offset of g_b.dst, value: 0 = game not loaded yet) / rel <off> <val> / mb <off>
//   dump <tag>  (writes <out>-<tag>.main (cave 0x3c461e0..0x3c47000 + hook words) and <out>-<tag>.mb)
//   expect_load <0|1>  (the program loads)
#include "dmnt_cheat_vm.hpp"
#include "dmnt_cheat_api.hpp"
#include <vector>
#include <string>
#include <fstream>
#include <sstream>
#include <cstdlib>
using namespace ams::dmnt::cheat;
namespace ams::hid { u64 g_keys; }
typedef std::vector<u8> B;
static const u64 RT = 0x5500000000, G = 0x7123400000;
static B rt, gm; static u64 var_off, rt_end, mb_lo; static long writes, bad, reads_bad;
static const u64 CAVE = 0x3c461e0, CAVE_END = 0x3c47000;
static const u64 SITES[] = {0x2c2172c, 0x935428, 0x9354e0, 0x2c21724};
static const u64 ROTAIL = 0x484c080, ROTAIL_END = 0x484d000;   // the page after the rodata (all-equipment list)
static u8 *at(u64 a, size_t n) {
    if (a >= RT && a + n <= RT + rt.size()) return &rt[a - RT];
    if (a >= G + 0x20000 && a + n <= G + 0x20000 + gm.size()) return &gm[a - G - 0x20000];
    return nullptr;
}
namespace ams::dmnt::cheat::impl {
Result ReadCheatProcessMemoryUnsafe(u64 a, void *o, size_t n) { u8 *p = at(a, n); if (!p) { reads_bad++; return 1; } memcpy(o, p, n); return 0; }
Result WriteCheatProcessMemoryUnsafe(u64 a, void *d, size_t n) {
    writes++;
    u8 *p = at(a, n);
    bool ok = false;
    if (p && a >= RT + mb_lo && a + n <= RT + rt.size()) ok = true;
    u64 m = a - G - 0x20000;
    if (p && m >= CAVE && m + n <= CAVE_END) ok = true;
    if (p && m >= ROTAIL && m + n <= ROTAIL_END) ok = true;
    for (u64 s : SITES) if (p && m == s && n == 4) ok = true;
    if (!ok) { bad++; fprintf(stderr, "write outside: %lx (%zu)\n", (unsigned long)a, n); return 1; }
    memcpy(p, d, n); return 0;
}
Result PauseCheatProcessUnsafe() { return 0; } Result ResumeCheatProcessUnsafe() { return 0; }
}
static B rd(const char *p) { std::ifstream f(p, std::ios::binary); return B(std::istreambuf_iterator<char>(f), {}); }
int main(int c, char **v) {
    rt = rd(v[1]); gm = rd(v[2]); B t = rd(v[3]);
    static CheatEntry e[0x80]; size_t n = 0;
    for (size_t i = 0; i < t.size();) {
        if (isspace(t[i])) i++;
        else if (t[i] == '[') { size_t j = i + 1; while (t[j] != ']') j++; n++;
            if (j - i - 1 > 0x3f) { puts("name too long"); return 1; }
            memcpy(e[n].definition.readable_name, &t[i + 1], j - i - 1); i = j + 1; }
        else { for (int k = 0; k < 8; k++) if (!isxdigit(t[i + k])) { printf("bad hex at %zu\n", i); return 1; }
            if (e[n].definition.num_opcodes >= 0x100) { printf("too many opcodes in %s\n", e[n].definition.readable_name); return 1; }
            e[n].definition.opcodes[e[n].definition.num_opcodes++] = strtoul(std::string((char *)&t[i], 8).c_str(), 0, 16); i += 8; }
    }
    static impl::CheatVirtualMachine vm; CheatProcessMetadata m{}; m.main_nso_extents.base = RT;
    std::ifstream s(v[4]); std::string line; bool loaded = false;
    while (std::getline(s, line)) {
        std::istringstream l(line); std::string op; l >> op;
        if (op == "on") { std::string rest; std::getline(l, rest); rest = rest.substr(rest.find_first_not_of(' '));
            std::string q = "|" + rest + "|"; int on = 0;
            for (size_t k = 1; k <= n; k++) { e[k].enabled = rest == "*" || q.find("|" + std::string(e[k].definition.readable_name) + "|") != std::string::npos; on += e[k].enabled; }
            loaded = vm.LoadProgram(e, 0x80);
            printf("on %-60.60s enabled=%d loaded=%d opcodes=%zu\n", rest.c_str(), on, loaded, vm.GetProgramSize()); }
        else if (op == "keys") { std::string h; l >> h; ams::hid::g_keys = strtoull(h.c_str(), 0, 16); }
        else if (op == "exec") { int k; l >> k; long w0 = writes; for (int i = 0; i < k; i++) vm.Execute(&m); printf("exec %d: writes %ld bad %ld\n", k, writes - w0, bad); }
        else if (op == "var") { std::string a, b; l >> a >> b; var_off = strtoull(a.c_str(), 0, 16); u64 val = strtoull(b.c_str(), 0, 16); memcpy(&rt[var_off], &val, 8); }
        else if (op == "rel") { std::string a, b; l >> a >> b; u64 o = strtoull(a.c_str(), 0, 16), val = RT + strtoull(b.c_str(), 0, 16); memcpy(&rt[o], &val, 8); }
        else if (op == "mb") { std::string a; l >> a; mb_lo = strtoull(a.c_str(), 0, 16); }
        else if (op == "poke") { std::string a, b; l >> a >> b; u64 o = strtoull(a.c_str(), 0, 16); u32 val = strtoul(b.c_str(), 0, 16); memcpy(&gm[o], &val, 4); }
        else if (op == "dump") { std::string tag; l >> tag; std::string p = std::string(v[5]) + "-" + tag;
            FILE *f = fopen((p + ".main").c_str(), "wb"); fwrite(&gm[0], 1, gm.size(), f); fclose(f);
            f = fopen((p + ".rt").c_str(), "wb"); fwrite(&rt[0], 1, rt.size(), f); fclose(f); }
        else if (op == "expect_load") { int x; l >> x; if (x != loaded) { printf("FAIL: load %d\n", loaded); return 1; } }
    }
    printf("total writes %ld, outside %ld, failed reads %ld\n", writes, bad, reads_bad);
    return bad ? 1 : 0;
}
