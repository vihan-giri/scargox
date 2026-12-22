// Freestanding ARM32 harness (build: clang --target=armv7a-linux-gnueabihf
// -mfloat-abi=softfp -mfpu=vfpv3-d16 -nostdlib -static -fuse-ld=lld
// -o harness tests/android_native_harness.c; run in a dir with
// libscargox.so: qemu-arm-static ./harness). Maps maps libscargox.so segments like
// the Android linker (RX + RW, gap unmapped), applies
// R_ARM_GLOB_DAT relocations to stub imports, then drives
// ANativeActivity_onCreate + full callback lifecycle.
typedef unsigned int u32; typedef int i32;
static long sys3(long n,long a,long b,long c){register long r7 __asm__("r7")=n;register long r0 __asm__("r0")=a;register long r1 __asm__("r1")=b;register long r2 __asm__("r2")=c;__asm__ volatile("svc 0":"+r"(r0):"r"(r7),"r"(r1),"r"(r2):"memory");return r0;}
static long sys6(long n,long a,long b,long c,long d,long e,long f){register long r7 __asm__("r7")=n;register long r0 __asm__("r0")=a;register long r1 __asm__("r1")=b;register long r2 __asm__("r2")=c;register long r3 __asm__("r3")=d;register long r4 __asm__("r4")=e;register long r5 __asm__("r5")=f;__asm__ volatile("svc 0":"+r"(r0):"r"(r7),"r"(r1),"r"(r2),"r"(r3),"r"(r4),"r"(r5):"memory");return r0;}
static int slen(const char*s){int n=0;while(s[n])n++;return n;}
static void puts_(const char*s){sys3(4,1,(long)s,slen(s));}
static void puthex(unsigned v){char buf[11];buf[0]='0';buf[1]='x';for(int i=0;i<8;i++){int d=(v>>((7-i)*4))&15;buf[2+i]=d<10?'0'+d:'a'+d-10;}buf[10]=0;puts_(buf);}
static void putdec(long v){char buf[16];int i=15;buf[i]=0;if(v==0){puts_("0");return;}if(v<0){puts_("-");v=-v;}while(v){buf[--i]='0'+v%10;v/=10;}puts_(buf+i);}
static void fail(const char*m){puts_("FAIL ");puts_(m);puts_("\n");sys3(1,1,0,0);}
// stub imports (order = nd_import_name 0..18)
typedef struct{int w,h,stride,format;void*bits;unsigned r[6];}Buf;
static unsigned px[720*1280];
static int st_lock(void*w,Buf*b,void*d){(void)w;(void)d;b->w=720;b->h=1280;b->stride=720;b->format=1;b->bits=px;return 0;}
static int st_unlock(void*w){(void)w;long nz=0;for(int i=0;i<720*1280;i++)if(px[i])nz++;puts_("unlock nonzero=");putdec(nz);puts_("\n");if(nz<100000)fail("draw produced too few pixels");return 0;}
static int st_geom(void*w,int a,int b,int c){(void)w;(void)a;(void)b;(void)c;return 0;}
static void* looper_cb;
static int st_attach(void*q,void*l,int id,void*cb,void*data){(void)q;(void)l;(void)data;looper_cb=cb;puts_("attachLooper ident=");putdec(id);puts_("\n");if(cb&&id!=-2)fail("attachLooper ident must be ALOOPER_POLL_CALLBACK (-2) with a callback");return 0;}
static void st_detach(void*q){(void)q;}
static int ev_type,ev_action,ev_key,have_ev;static float ev_x,ev_y;
static int st_getev(void*q,void**e){(void)q;if(!have_ev)return -1;*e=(void*)0x1234;have_ev=0;return 0;}
static int st_predisp(void*q,void*e){(void)q;(void)e;return 0;}
static void st_finish(void*q,void*e,int h){(void)q;(void)e;puts_("finish handled=");putdec(h);puts_("\n");}
static void* st_looper(int o){(void)o;return (void*)0x5678;}
static int st_evtype(void*e){(void)e;return ev_type;}
static int st_motion_action(void*e){(void)e;return ev_action;}
static float st_getx(void*e,int i){(void)e;(void)i;return ev_x;}
static float st_gety(void*e,int i){(void)e;(void)i;return ev_y;}
static int st_log(int p,const char*t,const char*f){(void)p;puts_("LOG ");puts_(t);puts_(" ");puts_(f);puts_("\n");return 0;}
static void st_show(void*a,int f){(void)a;(void)f;puts_("showSoftInput\n");}
static void st_hide(void*a,int f){(void)a;(void)f;puts_("hideSoftInput\n");}
static int st_keyaction(void*e){(void)e;return ev_action;}
static int st_keycode(void*e){(void)e;return ev_key;}
static int st_meta(void*e){(void)e;return 0;}
static void* stubs[19]={(void*)st_lock,(void*)st_unlock,(void*)st_geom,(void*)st_attach,(void*)st_detach,(void*)st_getev,(void*)st_predisp,(void*)st_finish,(void*)st_looper,(void*)st_evtype,(void*)st_motion_action,(void*)st_getx,(void*)st_gety,(void*)st_log,(void*)st_show,(void*)st_hide,(void*)st_keyaction,(void*)st_keycode,(void*)st_meta};
static unsigned char filebuf[262144];
static unsigned rd32(unsigned char*p){return p[0]|p[1]<<8|p[2]<<16|(unsigned)p[3]<<24;}
// Call fn(a,b,0) with sentinel values in callee-saved
// r7/r11; return bitmask of which survived (3 = both).
// Regression test for the round-2 Redmi 9 crash: the
// ARM32 backend used r11 as its globals base and r7 as
// the syscall number without saving the framework
// caller's copies (AAPCS callee-saved violation).
int call_sentinel(void*fn,void*a,void*b);
__asm__(
".globl call_sentinel\n"
"call_sentinel:\n"
"push {r4-r11, lr}\n"
"mov r4, r0\n"
"mov r0, r1\n"
"mov r1, r2\n"
"mov r2, #0\n"
"ldr r7, =0x11111111\n"
"ldr r11, =0x22222222\n"
"blx r4\n"
"mov r3, #0\n"
"ldr r0, =0x11111111\n"
"cmp r7, r0\n"
"addeq r3, r3, #1\n"
"ldr r0, =0x22222222\n"
"cmp r11, r0\n"
"addeq r3, r3, #2\n"
"mov r0, r3\n"
"pop {r4-r11, lr}\n"
"bx lr\n"
".ltorg\n");
void _start(void){
 long fd=sys3(5,(long)"libscargox.so",0,0); if(fd<0)fail("open so");
 long n=sys3(3,fd,(long)filebuf,sizeof filebuf); if(n<=0)fail("read so");
 puts_("so bytes=");putdec(n);puts_("\n");
 unsigned phoff=rd32(filebuf+28); int phnum=filebuf[44]|filebuf[45]<<8;
 // reserve 256KB, then map each LOAD at its vaddr offset
 long base=sys6(192,0,262144,0,0x22,-1,0); if(base<0)fail("reserve");
 for(int i=0;i<phnum;i++){unsigned char*ph=filebuf+phoff+i*32;unsigned type=rd32(ph);if(type!=1)continue;
  unsigned off=rd32(ph+4),va=rd32(ph+8),fsz=rd32(ph+16),msz=rd32(ph+20),fl=rd32(ph+24);
  int prot=0; if(fl&4)prot|=1; if(fl&2)prot|=2; if(fl&1)prot|=4;
  unsigned start=va&~4095u; unsigned end=(va+msz+4095)&~4095u;
  long r=sys6(192,base+start,end-start,3,0x32,-1,0); if(r<0)fail("map load");
  unsigned char*dst=(unsigned char*)(base+va);
  for(unsigned j=0;j<fsz;j++)dst[j]=filebuf[off+j];
  for(unsigned j=fsz;j<msz;j++)dst[j]=0;
  if(sys3(125,base+start,end-start,prot)<0)fail("mprotect");
  puts_("LOAD va=");puthex(va);puts_(" fsz=");puthex(fsz);puts_(" msz=");puthex(msz);puts_(" prot=");putdec(prot);puts_("\n");
 }
 // dynamic: find REL/RELSZ/SYMTAB/STRTAB
 unsigned dynoff=0;for(int i=0;i<phnum;i++){unsigned char*ph=filebuf+phoff+i*32;if(rd32(ph)==2)dynoff=rd32(ph+4);}
 unsigned rel=0,relsz=0,symtab=0,strtab=0;
 for(int i=0;;i++){unsigned tag=rd32(filebuf+dynoff+i*8),val=rd32(filebuf+dynoff+i*8+4);if(tag==0)break;
  if(tag==17)rel=val; if(tag==18)relsz=val; if(tag==6)symtab=val; if(tag==5)strtab=val;}
 puts_("rel=");puthex(rel);puts_(" relsz=");putdec(relsz);puts_("\n");
 // apply GLOB_DAT: sym index -> stub by import order (sym 1..19)
 for(unsigned i=0;i<relsz/8;i++){unsigned char*r=filebuf+rel+i*8;unsigned off=rd32(r),info=rd32(r+4);
  unsigned sym=info>>8,type=info&255;
  if(type!=21)fail("unexpected reloc type");
  if(sym<1||sym>19)fail("reloc sym out of range");
  *(unsigned*)(base+off)=(unsigned)stubs[sym-1]+*(unsigned*)(base+off);
 }
 // find ANativeActivity_onCreate in dynsym (22 entries)
 unsigned oncreate=0;
 for(int i=0;i<64;i++){unsigned char*s=filebuf+symtab+i*16;unsigned name=rd32(s);
  const char*nm=(const char*)(filebuf+strtab+name);
  const char*want="ANativeActivity_onCreate";int eq=1;for(int j=0;want[j];j++)if(nm[j]!=want[j])eq=0;
  if(eq&&nm[24]==0){oncreate=rd32(s+4);break;}}
 if(!oncreate)fail("onCreate symbol not found");
 puts_("onCreate vaddr=");puthex(oncreate);puts_("\n");
 typedef void(*cb1)(void*);typedef void(*cb2)(void*,void*);typedef void(*cbf)(void*,int);
 void (*onCreate)(void*,void*,int)=(void*)(base+oncreate);
 static void* callbacks[16]; static void* activity[16];
 static char internal[]="/tmp/ndharness/files";
 activity[0]=callbacks;activity[4]=internal;activity[5]=internal;
 sys3(39,(long)"/tmp/ndharness/files",0755,0);
 {int m=call_sentinel((void*)onCreate,activity,0);puts_("onCreate sentinel mask=");putdec(m);puts_("\n");if(m!=3)fail("r7/r11 not preserved by onCreate");}puts_("onCreate returned\n");
 for(int i=0;i<16;i++){puts_("cb[");putdec(i);puts_("]=");puthex((unsigned)callbacks[i]);puts_("\n");}
 for(int i=0;i<16;i++) if(!callbacks[i])fail("a callback slot is NULL");
 {int m=call_sentinel(callbacks[7],activity,(void*)0x9999);puts_("winCreated sentinel mask=");putdec(m);puts_("\n");if(m!=3)fail("r7/r11 not preserved by winCreated");}puts_("winCreated returned\n");
 ((cbf)callbacks[6])(activity,1);puts_("focus returned\n");
 ((cb2)callbacks[11])(activity,(void*)0x7777);puts_("inputCreated returned\n");
 if(!looper_cb)fail("no looper cb");
 int(*inputcb)(int,int,void*)=looper_cb;
 ev_type=2;ev_action=0;ev_x=360;ev_y=1200;have_ev=1;{int r=inputcb(0,0,0);puts_("touch down -> ");putdec(r);puts_("\n");if(r!=1)fail("input cb must return 1 to stay registered");}
 ev_type=2;ev_action=1;have_ev=1;puts_("touch up -> ");putdec(inputcb(0,0,0));puts_("\n");
 // tap Settings tab area then form field, type "ab"
 ev_type=2;ev_action=0;ev_x=600;ev_y=1200;have_ev=1;inputcb(0,0,0);
 ev_type=2;ev_action=1;have_ev=1;inputcb(0,0,0);puts_("tab tap done\n");
 ev_type=1;ev_action=0;ev_key=29;have_ev=1;inputcb(0,0,0);
 ev_type=1;ev_action=0;ev_key=30;have_ev=1;inputcb(0,0,0);puts_("keys done\n");
 ((cb2)callbacks[8])(activity,(void*)0x9999);puts_("resized returned\n");
 ((cb2)callbacks[9])(activity,(void*)0x9999);puts_("redrawNeeded returned\n");
 ((cb2)callbacks[13])(activity,(void*)0x9999);puts_("contentRect returned\n");
 ((cb2)callbacks[14])(activity,(void*)0x9999);puts_("configChanged returned\n");
 ((cb2)callbacks[10])(activity,(void*)0x9999);puts_("winDestroyed returned\n");
 ((cb2)callbacks[12])(activity,(void*)0x7777);puts_("inputDestroyed returned\n");
 ((cb1)callbacks[5])(activity);puts_("destroy returned\n");
 onCreate(activity,0,0);((cb2)callbacks[7])(activity,(void*)0x9999);puts_("relaunch ok\n");
 {long bfd=sys3(5,(long)"/tmp/ndharness/files/scargox-boot.log",0,0);if(bfd<0)fail("boot log missing");static char blog[8192];long bn=sys3(3,bfd,(long)blog,sizeof blog-1);if(bn<=0)fail("boot log empty");blog[bn]=0;int found=0;for(long i=0;i+5<bn;i++)if(blog[i]=='b'&&blog[i+1]=='o'&&blog[i+2]=='o'&&blog[i+3]=='t'&&blog[i+4]=='5')found=1;if(!found)fail("boot log has no boot5 line");puts_("boot log ok\n");}
 puts_("ALL PASS\n");
 sys3(1,0,0,0);
}
unsigned __aeabi_uidiv(unsigned a,unsigned b){unsigned q=0;if(!b)return 0;while(a>=b){a-=b;q++;}return q;}
int __aeabi_idiv(int a,int b){int s=1;if(a<0){a=-a;s=-s;}if(b<0){b=-b;s=-s;}return s*(int)__aeabi_uidiv(a,b);}
