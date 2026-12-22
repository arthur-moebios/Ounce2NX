import sys,struct
def lz4(s,n):
    o=bytearray();i=0
    while i<len(s):
        t=s[i];i+=1;l=t>>4
        if l==15:
            while True:
                b=s[i];i+=1;l+=b
                if b!=255:break
        o+=s[i:i+l];i+=l
        if i>=len(s):break
        d=s[i]|s[i+1]<<8;i+=2;m=t&15
        if m==15:
            while True:
                b=s[i];i+=1;m+=b
                if b!=255:break
        m+=4;p=len(o)-d
        if d>=m:o+=o[p:p+m]
        else:
            for k in range(m):o.append(o[p+k])
    assert len(o)==n,(len(o),n);return bytes(o)
f=open(sys.argv[1],'rb').read();assert f[:4]==b'NSO0'
fl=struct.unpack_from('<I',f,0xc)[0];print('build',f[0x40:0x60].hex(),'flags',fl)
img=bytearray()
for k in range(3):
    off,mem,sz=struct.unpack_from('<III',f,0x10+16*k);c=struct.unpack_from('<I',f,0x60+4*k)[0]
    d=lz4(f[off:off+c],sz) if fl>>k&1 else f[off:off+sz]
    img.extend(b'\0'*(mem-len(img)));img+=d;print(k,hex(mem),hex(sz))
open(sys.argv[2],'wb').write(img)
