#include "dmnt_cheat_vm.hpp"
#include "dmnt_cheat_api.hpp"
#include <vector>
#include <string>
#include <cstdlib>
#include <random>
#include <set>
using namespace ams::dmnt::cheat; typedef std::vector<u8> B;
static const u64 RT=0x5500000000,M=0x7123420000,SV=0x2100000000,TU=0x2200000000;
// Os campos de cada versão do jogo: run2 <cheats.txt> <var> [3.0.0] (sem o terceiro: 2.0.1).
static u64 VT=0x322c1d8,SAVE=0x3561930,GOT=0x3483b70,ROOT=0x36ca678,ABIL=0x4a26a8+12,BAG=0x13d5150,COINS=0x7416ac,PPF=0x250c50,CAP0=0x260,CAP1=0x280,GSIZE=0x36d0000; static u64 var; static B g,sv,tu; static B rt(8); static long w,wout,rd_; static bool up=true;
static u8* at(u64 a,size_t n){auto f=[&](u64 b,B&v)->u8*{return a>=b&&a+n<=b+v.size()?&v[a-b]:nullptr;}; if(auto p=f(RT+var,rt))return p; if(!up)return nullptr; if(auto p=f(M,g))return p; if(auto p=f(SV,sv))return p; return f(TU,tu);}
namespace ams::dmnt::cheat::impl{
Result ReadCheatProcessMemoryUnsafe(u64 a,void*o,size_t n){rd_++;u8*p=at(a,n);if(!p)return 1;memcpy(o,p,n);return 0;}
Result WriteCheatProcessMemoryUnsafe(u64 a,void*d,size_t n){u8*p=at(a,n);w++;if(!p||a<SV||a>=SV+sv.size()){wout++;return 1;}memcpy(p,d,n);return 0;}
Result PauseCheatProcessUnsafe(){return 0;} Result ResumeCheatProcessUnsafe(){return 0;}}
#define CK(x) do{if(!(x)){printf("FALHOU linha %d\n",__LINE__);exit(1);}}while(0)
template<class T>void P(B&v,u64 o,T x){memcpy(&v[o],&x,sizeof x);} template<class T>T G(B&v,u64 o){T x;memcpy(&x,&v[o],sizeof x);return x;}
int main(int c,char**v){
 var=strtoull(v[2],0,0);
 if(c>3&&std::string(v[3])=="3.0.0"){VT=0x33961f8;SAVE=0x36e3e78;GOT=0x35fa578;ROOT=0x3852568;ABIL=0x4aebac+12;BAG=0x1402620;COINS=0x75f794;PPF=0x25d150;CAP0=0x264;CAP1=0x284;GSIZE=0x3860000;}P(rt,0,M-0x20000);
 FILE*f=fopen(v[1],"rb");std::string t;int ch;while((ch=fgetc(f))!=EOF)t+=ch;
 static CheatEntry e[0x80];size_t n=0;for(size_t i=0;i<t.size();){if(isspace(t[i]))i++;else if(t[i]=='['){size_t j=t.find(']',i);n++;CK(j-i-1<0x3f);memcpy(e[n].definition.readable_name,&t[i+1],j-i-1);i=j+1;}else{for(int k=0;k<8;k++)CK(isxdigit(t[i+k]));CK(e[n].definition.num_opcodes<0x100);e[n].definition.opcodes[e[n].definition.num_opcodes++]=strtoul(t.substr(i,8).c_str(),0,16);i+=8;}}
 static impl::CheatVirtualMachine vm;CheatProcessMetadata m{};m.main_nso_extents.base=RT;std::mt19937 r(7);
 auto go=[&](std::string nm){int on=0;for(size_t k=1;k<=n;k++){e[k].enabled=nm==e[k].definition.readable_name;on+=e[k].enabled;}CK(on==1);CK(vm.LoadProgram(e,0x80));w=rd_=0;vm.Execute(&m);};
 auto fresh=[&](int tier){g.assign(GSIZE,0);sv.assign(0x14c0000,0);tu.assign(0x1000,0);for(auto&x:sv)x=r();
  P<u64>(g,SAVE,SV);P<u64>(g,GOT,M+ROOT);P<u64>(g,ROOT,TU);P<u64>(tu,0,TU+0x100);
  u32 caps[5]={100,120,150,200,250};P<u32>(tu,0x100+CAP0,caps[0]);for(int i=0;i<4;i++)P<u32>(tu,0x100+CAP1+4*i,caps[i+1]);
  u16 ab=G<u16>(sv,ABIL)&~0x3c0;for(int i=0;i<tier;i++)ab|=1<<(6+i);P<u16>(sv,ABIL,ab);
  for(int i=0;i<130;i++){u64 s=BAG+16*i;P<u64>(sv,s,M+VT);u32 it=r();int k=r()%4;if(!k){it&=~0x1fffu;sv[s+12]=0;}else{it=(it&~0x1fffu)|(1+r()%4599);sv[s+12]=(k==1?1:k==2?1+r()%99:99);}P<u32>(sv,s+8,it);}
  return caps[tier];};
 for(int rep=0;rep<40;rep++){
  for(int least=1;least<=2;least++){fresh(rep%5);B x=sv;long exp=0;for(int i=0;i<130;i++){u64 s=BAG+16*i;if((G<u32>(x,s+8)&0x1fff)&&x[s+12]>=least&&x[s+12]<99){x[s+12]=99;exp++;}}
   go(least==1?"Bolsa: todos os itens x99":"Bolsa: x99 so onde ja tem 2 ou mais");CK(sv==x&&w==exp&&!wout);long reads=rd_;go(least==1?"Bolsa: todos os itens x99":"Bolsa: x99 so onde ja tem 2 ou mais");CK(sv==x&&w==0);if(!rep)printf("bolsa>=%d ok: %ld espacos alterados, %ld leituras por passada\n",least,exp,reads);}
  fresh(0);u32 cs[4]={0,182850,999998,999999};P<u32>(sv,COINS,cs[rep%4]);B x=sv;P<u32>(x,COINS,999999);go("Moedas 999999");CK(sv==x);
  u32 cap=fresh(rep%5);u16 a=r()%260,b=r()%260;P<u16>(sv,PPF+8,a);P<u16>(sv,PPF+10,b);x=sv;P<u16>(x,PPF+8,a<cap?cap:a);P<u16>(x,PPF+10,b<cap?cap:b);go("PP sempre cheio");CK(sv==x);}
 puts("moedas ok\nPP ok (5 niveis)");
 const char*N[]={"Bolsa: todos os itens x99","Bolsa: x99 so onde ja tem 2 ou mais","Moedas 999999","PP sempre cheio"};
 for(auto q:N){fresh(1);B x=sv;P<u64>(g,SAVE,0);go(q);CK(sv==x&&w==0); fresh(1);P<u64>(sv,BAG,M+VT+8);x=sv;go(q);CK(sv==x&&w==0); fresh(1);x=sv;up=false;go(q);CK(sv==x&&w==0);up=true;}
 fresh(1);P<u32>(tu,0x100+CAP1,0);{B x=sv;go("PP sempre cheio");CK(sv==x&&w==0);}
 puts("sem save / estrutura diferente / jogo nao carregado: nada escrito");
 for(size_t k=1;k<=n;k++)e[k].enabled=true;CK(vm.LoadProgram(e,0x80));printf("todos juntos: %zu de 1024 opcodes\n",vm.GetProgramSize());
}
