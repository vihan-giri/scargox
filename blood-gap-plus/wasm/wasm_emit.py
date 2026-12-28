"""Minimal WebAssembly emitter prototype (hand-encoded binary, no toolchain).
Compiles an integer arithmetic expression over params a,b to a .wasm module
exporting f(i32,i32)->i32. Proves encoding seam; a real Scargox wasm backend
needs codegen+runtime in selfhost/ (see ../ROADMAP.md)."""
OPS={"+":0x6a,"-":0x6b,"*":0x6c,"/":0x6d}  # i32.add/sub/mul/div_s

def leb(n):
    out=bytearray()
    while True:
        b=n&0x7f; n>>=7
        if n: out.append(b|0x80)
        else: out.append(b); return bytes(out)
def section(i,payload): return bytes([i])+leb(len(payload))+payload
def vec(items): return leb(len(items))+b"".join(items)

def compile_expr(expr):
    """expr: tuple tree, leaves 'a'/'b'/int, nodes (op,left,right)."""
    code=bytearray()
    def emit(e):
        if e=="a": code.extend([0x20,0x00])
        elif e=="b": code.extend([0x20,0x01])
        elif isinstance(e,int): code.append(0x41); code.extend(leb(e if e>=0 else e+0x80))
        else: emit(e[1]); emit(e[2]); code.append(OPS[e[0]])
    emit(expr); code.append(0x0b)
    types=section(1,vec([b"\x60\x02\x7f\x7f\x01\x7f"]))
    funcs=section(3,vec([b"\x00"]))
    exports=section(7,vec([leb(1)+b"f"+b"\x00\x00"]))
    body=leb(0)+bytes(code)  # 0 locals
    codes=section(10,vec([leb(len(body))+body]))
    return b"\x00asm\x01\x00\x00\x00"+types+funcs+exports+codes

if __name__=="__main__":
    import pathlib
    wasm=compile_expr(("+",("*","a","b"),1))  # f(a,b)=a*b+1
    p=pathlib.Path(__file__).with_name("demo.wasm"); p.write_bytes(wasm)
    print(f"wrote {p} ({len(wasm)} bytes) magic={wasm[:4]!r}")
