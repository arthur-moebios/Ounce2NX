import sys,re,struct,random
from unicorn import *; from unicorn.arm64_const import *
img=bytearray(open(sys.argv[1],'rb').read()); ini=open(sys.argv[2]).read()
CAVE=0x5000000; DATA=0x6000000
def enc(tok,site):
    m=re.match(r'b:(\w+)\+0x(\w+)',tok)
    if not m: return int(tok,16)
    t=int(m[2],16)+(CAVE if m[1]=='cave' else 0); return 0x14000000|(((t-site)>>2)&0x3ffffff)
P={};old=0
for l in ini.splitlines():
    m=re.match(r'patch = @(\S+) main\+0x(\w+) (0x\w+) (\S+)',l)
    if m:
        a=int(m[2],16); assert struct.unpack_from('<I',img,a)[0]==int(m[3],16),l; old+=1
        P.setdefault(m[1],{})[a]=enc(m[4],a)
print('palavras originais conferidas no main:',old)
import importlib.util,os; sys.dont_write_bytecode=True
_s=importlib.util.spec_from_file_location('gc',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','gerar-cheat.py'))
gc=importlib.util.module_from_spec(_s);_s.loader.exec_module(gc)
V=[V for V in gc.VERSOES.values() if os.path.basename(sys.argv[2])==V['ini']][0]
for a,g in V['guard'].items(): assert struct.unpack_from('<I',img,a+4)[0]==g,hex(a)
assert set(V['guard'])==set(a for p in P.values() for a in p)
assert not any(img[V['pad'][0]:V['pad'][1]]),'o fim do texto não é zero'
print('guardas do gerar-cheat.py conferidas:',len(V['guard']),'; fim do texto zerado: 0x%x..0x%x'%V['pad'])
def mk(opt):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM); u.mem_map(0,(len(img)+0xfffff)&~0xfffff); u.mem_write(0,bytes(img))
    u.mem_map(CAVE,0x4000); u.mem_map(DATA,0x10000)
    for l in ini.splitlines():
        if l.startswith('code = '):
            t=l.split()[2:]; o=int(t[0][5:],16)
            for i,w in enumerate(t[1:]): u.mem_write(CAVE+o+4*i,struct.pack('<I',enc(w,CAVE+o+4*i)))
    for a,w in P[opt].items(): u.mem_write(a,struct.pack('<I',w))
    cp=u.reg_read(UC_ARM64_REG_CPACR_EL1); u.reg_write(UC_ARM64_REG_CPACR_EL1,cp|3<<20); return u
# Os pontos de cada versão do jogo; o .ini diz qual (pelo ponto da corrida).
VER={0x6d8c50:dict(run=0x6d8c50,drops=0x79761c,text=0xe95614,avail=0x74df10,cost=0x74e1bc,take=0x74f380,fill=0xeee154,fill_to=0xeee188,qty=0xeee1a0),
     0x75b3c0:dict(run=0x75b3c0,drops=0x823fa4,text=0xf8b254,avail=0x7d5b98,cost=0x7d5e3c,take=0x7d7020,fill=0xfe9fd4,fill_to=0xfea008,qty=0xfea020)}
A=VER[int(re.search(r'@run:x125 main\+0x(\w+)',ini)[1],16)]
f2i=lambda f:struct.unpack('<I',struct.pack('<f',f))[0]; i2f=lambda i:struct.unpack('<f',struct.pack('<I',i))[0]
X=lambda n:globals()['UC_ARM64_REG_%s'%n]
N=3000;random.seed(1)
PRES=['X%d'%i for i in range(19,29)]+['X29','X30','SP']+['D8','D9','D11','D12','D13','D14','D15']
def run(u,a,b,chk=True,skip=()):
    pre={r:u.reg_read(X(r)) for r in PRES if r not in skip}
    u.emu_start(a,b,count=400); assert u.reg_read(UC_ARM64_REG_PC)==b,hex(u.reg_read(UC_ARM64_REG_PC))
    for r,v in pre.items(): assert u.reg_read(X(r))==v,r
for o,k in(('run:x125',1.25),('run:x150',1.5),('run:x200',2.0)):
    u=mk(o)
    for _ in range(N):
        s=f2i(random.choice([0,random.uniform(0,2000)]));w=random.choice([1,2]);u.reg_write(X('S0'),s);u.reg_write(X('X26'),w)
        run(u,A['run'],A['run']+4); e=f2i(i2f(s)*k) if w==2 else s
        assert u.reg_read(X('S0'))==e==u.reg_read(X('S10'))
    print(o,'ok')
for o,k in(('drops:x2',2),('drops:x3',3)):
    u=mk(o)
    for _ in range(N):
        n=random.choice([0,1,2,3,4,4,9]);st=bytearray(random.randbytes(0x50));u.mem_write(DATA,bytes(st));u.mem_write(DATA+0x100,struct.pack('<I',n))
        u.reg_write(X('X19'),DATA+0x100);u.reg_write(X('X20'),DATA);run(u,A['drops'],A['drops']+4)
        if n<=4:
            for i in range(n): st[i*16+12]=min(255,st[i*16+12]*k)
        assert u.mem_read(DATA,0x50)==st and u.reg_read(X('W8'))==n
    u.reg_write(X('X20'),0);run(u,A['drops'],A['drops']+4);print(o,'ok')
u=mk('text:instant')
for s in [0.0,0.1,0.5,3.0,-1.0]+[random.uniform(0,9) for _ in range(N)]:
    u.reg_write(X('X19'),DATA);u.reg_write(X('S0'),f2i(s));run(u,A['text'],A['text']+4)
    assert struct.unpack('<f',u.mem_read(DATA+0x200,4))[0]==(1000.0 if s>0 else i2f(f2i(s)))
print('text ok')
for o in('craft:keep','craft:free'):
    u=mk(o)
    for _ in range(N):
        lo=random.choice([0,1,0x5da,0x5db,0x5dc,0xffff,random.getrandbits(16),random.getrandbits(32)]);hi=random.choice([0,1]);x=hi<<32|lo
        u.reg_write(X('X0'),x);run(u,A['avail'],A['avail']+8); v=((lo-1)&0xffff)<0x5db and hi==0
        assert u.reg_read(X('X8'))==x and u.reg_read(X('X2'))==(1 if v else hi)
    # cost wrapper: whatever the answer, go on as paid
    for w in(0,1): u.reg_write(X('X0'),w);run(u,A['cost'],A['cost']+4)
    u.reg_write(X('X2'),7);run(u,A['take'],A['take']+4);assert u.reg_read(X('X2'))==0
    if o=='craft:free':
        for w in(0,5):
            u.reg_write(X('X0'),w);run(u,A['fill'],A['fill_to'])
        for w in[0,1,5,99]:
            u.reg_write(X('X0'),w);run(u,A['qty'],A['qty']+4,skip=('X22',));assert u.reg_read(X('W22'))==(w or 99)==u.reg_read(X('W0'))
    print(o,'ok')
