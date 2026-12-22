// run <img> <cheats.txt> <var> <saida|-> <mapeado 0/1> <cena1> [cena2 ...]; cena: nomes separados por '|', "*" = todos
#include "dmnt_cheat_vm.hpp"
#include "dmnt_cheat_api.hpp"
#include <vector>
#include <string>
#include <cstdlib>
using namespace ams::dmnt::cheat;
static std::vector<u8> g; static const u64 RT=0x5500000000,G=0x7123400000; static u64 var, text_end=0x274a000 /* fim do texto do main; env O2N_TEXT_END (3.0.0: 0x2890000) */; static bool mapped; static long writes,bad;
static u8* at(u64 a,size_t n){static u8 rt[8]; if(a==RT+var&&n==8){u64 v=G;memcpy(rt,&v,8);return rt;} if(mapped&&a>=G+0x20000&&a+n<=G+0x20000+g.size())return &g[a-G-0x20000]; return nullptr;}
namespace ams::dmnt::cheat::impl{
Result ReadCheatProcessMemoryUnsafe(u64 a,void*o,size_t n){u8*p=at(a,n);if(!p)return 1;memcpy(o,p,n);return 0;}
Result WriteCheatProcessMemoryUnsafe(u64 a,void*d,size_t n){u8*p=at(a,n);writes++;if(!p||a<G||a+n>G+0x20000+text_end){bad++;return 1;}memcpy(p,d,n);return 0;}
Result PauseCheatProcessUnsafe(){return 0;} Result ResumeCheatProcessUnsafe(){return 0;}}
int main(int c,char**v){
 auto rd=[](const char*p){std::vector<u8> b;FILE*f=fopen(p,"rb");fseek(f,0,2);b.resize(ftell(f));rewind(f);if(fread(b.data(),1,b.size(),f)!=b.size())abort();fclose(f);return b;};
 if(getenv("O2N_TEXT_END"))text_end=strtoull(getenv("O2N_TEXT_END"),0,0);
 g=rd(v[1]);auto t=rd(v[2]);var=strtoull(v[3],0,0);mapped=atoi(v[5]);
 static CheatEntry e[0x80]; size_t n=0;
 for(size_t i=0;i<t.size();){if(isspace(t[i]))i++;else if(t[i]=='['){size_t j=i+1;while(t[j]!=']')j++;n++;if(j-i-1>0x3f)abort();memcpy(e[n].definition.readable_name,&t[i+1],j-i-1);i=j+1;}else{for(int k=0;k<8;k++)if(!isxdigit(t[i+k]))abort();if(e[n].definition.num_opcodes>=0x100)abort();e[n].definition.opcodes[e[n].definition.num_opcodes++]=strtoul(std::string((char*)&t[i],8).c_str(),0,16);i+=8;}}
 static impl::CheatVirtualMachine vm; CheatProcessMetadata m{}; m.main_nso_extents.base=RT;
 for(int s=6;s<c;s++){std::string q="|"+std::string(v[s])+"|";int on=0;for(size_t k=1;k<=n;k++){e[k].enabled=q=="|*|"||q.find("|"+std::string(e[k].definition.readable_name)+"|")!=std::string::npos;on+=e[k].enabled;}
  bool l=vm.LoadProgram(e,0x80);writes=0;vm.Execute(&m);long w1=writes;writes=0;vm.Execute(&m);printf("%-34s ligados=%d carregou=%d opcodes=%zu escritas=%ld depois=%ld fora=%ld\n",v[s],on,l,vm.GetProgramSize(),w1,writes,bad);}
 if(v[4][0]!='-'){FILE*f=fopen(v[4],"wb");fwrite(g.data(),1,g.size(),f);fclose(f);}
}
