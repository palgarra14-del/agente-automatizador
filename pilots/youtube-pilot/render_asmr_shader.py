"""Headless EGL/GLES shader renderer (Mesa llvmpipe supported).
No network. 6-second original scene, bounded resolution and CPU concurrency.
Render full-screen 3D SDF geometry at every frame, not image animation.
"""
import argparse,ctypes as C,os,subprocess,time
from pathlib import Path
from PIL import Image
os.environ.setdefault('LP_NUM_THREADS','5')
P=C.c_void_p;I=C.c_int;U=C.c_uint;F=C.c_float

def bind(lib,n,r,args):
    f=getattr(lib,n);f.restype=r;f.argtypes=args;return f

def context(w,h):
    E=C.CDLL('libEGL.so.1')
    def e(n,r,*args):return bind(E,n,r,list(args))
    d=e('eglGetPlatformDisplay',P,U,P,C.POINTER(I))(0x31DD,None,None)
    a=I();b=I()
    if not e('eglInitialize',U,P,C.POINTER(I),C.POINTER(I))(d,C.byref(a),C.byref(b)):raise RuntimeError('EGL init failed')
    if not e('eglBindAPI',U,U)(0x30A0):raise RuntimeError('GLES API unavailable')
    cfg=P();num=I()
    attr=(I*13)(0x3033,1,0x3040,4,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3038)
    if not e('eglChooseConfig',U,P,C.POINTER(I),C.POINTER(P),I,C.POINTER(I))(d,attr,C.byref(cfg),1,C.byref(num)) or not num.value:raise RuntimeError('No EGL config')
    ctx=e('eglCreateContext',P,P,P,P,C.POINTER(I))(d,cfg,None,(I*3)(0x3098,3,0x3038))
    surf=e('eglCreatePbufferSurface',P,P,P,C.POINTER(I))(d,cfg,(I*5)(0x3057,w,0x3056,h,0x3038))
    if not ctx or not surf or not e('eglMakeCurrent',U,P,P,P,P)(d,surf,surf,ctx):raise RuntimeError('EGL context failed')
    return E,d,ctx,surf

def gl_renderer(w,h,source, surface_shape=None):
    keep=context(w,h)
    G=C.CDLL('libGLESv2.so.2')
    def g(n,r,*args):return bind(G,n,r,list(args))
    print('Renderer:',g('glGetString',C.c_char_p,U)(0x1F01).decode(),flush=True)
    def shader(kind,s):
        id=g('glCreateShader',U,U)(kind)
        src=C.c_char_p(s.encode())
        g('glShaderSource',None,U,I,C.POINTER(C.c_char_p),C.POINTER(I))(id,1,C.byref(src),None)
        g('glCompileShader',None,U)(id)
        ok=I();g('glGetShaderiv',None,U,U,C.POINTER(I))(id,0x8B81,C.byref(ok))
        if not ok.value:
            log=C.create_string_buffer(8192);g('glGetShaderInfoLog',None,U,I,C.POINTER(I),P)(id,8192,None,log)
            raise RuntimeError(log.value.decode())
        return id
    vertex="#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0.,1.);}\n"
    pg=g('glCreateProgram',U)()
    for id in (shader(0x8B31,vertex),shader(0x8B30,source)):g('glAttachShader',None,U,U)(pg,id)
    g('glLinkProgram',None,U)(pg)
    ok=I();g('glGetProgramiv',None,U,U,C.POINTER(I))(pg,0x8B82,C.byref(ok))
    if not ok.value:raise RuntimeError('Shader link failed')
    g('glUseProgram',None,U)(pg);g('glViewport',None,I,I,I,I)(0,0,w,h)
    loc=g('glGetUniformLocation',I,U,C.c_char_p)
    g('glUniform2f',None,I,F,F)(loc(pg,b'res'),w,h)
    tl=loc(pg,b'time');settime=g('glUniform1f',None,I,F)
    draw=g('glDrawArrays',None,U,I,I);read=g('glReadPixels',None,I,I,I,I,U,U,P)
    data=C.create_string_buffer(w*h*4)
    if surface_shape is not None:
        nx,nz=surface_shape
        tex=U();g('glGenTextures',None,I,C.POINTER(U))(1,C.byref(tex))
        g('glBindTexture',None,U,U)(0x0DE1,tex)
        param=g('glTexParameteri',None,U,U,I)
        for name,value in ((0x2801,0x2600),(0x2800,0x2600),(0x2802,0x812F),(0x2803,0x812F)):
            param(0x0DE1,name,value)
        g('glTexImage2D',None,U,I,I,I,I,I,U,U,P)(0x0DE1,0,0x822E,nx,nz,0,0x1903,0x1406,None)
        g('glUniform1i',None,I,I)(loc(pg,b'heightfield'),0)
        upload=g('glTexSubImage2D',None,U,I,I,I,I,I,U,U,P)
        pl=loc(pg,b'toolPose');setpose=g('glUniform3f',None,I,F,F,F)
    def render(t,surface=None,pose=None):
        if surface_shape is not None:
            import numpy as np
            surface=np.ascontiguousarray(surface,dtype=np.float32)
            if surface.shape!=(nz,nx) or pose is None:raise ValueError('surface dimensions or tool pose missing')
            upload(0x0DE1,0,0,0,nx,nz,0x1903,0x1406,surface.ctypes.data)
            setpose(pl,*pose)
        settime(tl,t);draw(4,0,3);read(0,0,w,h,0x1908,0x1401,data)
        return Image.frombytes('RGBA',(w,h),data.raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert('RGB')
    return render

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    p.add_argument('--width',type=int,choices=[270,360,432,540,720],default=432)
    p.add_argument('--fps',type=int,choices=[12,24,30],default=24)
    p.add_argument('--still',type=float)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError(a.output)
    if a.still is not None and not 0<=a.still<=6:raise ValueError('still outside scene')
    w=a.width;h=w*16//9
    render=gl_renderer(w,h,Path(__file__).with_name('asmr_gel.frag').read_text())
    then=time.monotonic()
    if a.still is not None:
        render(a.still).save(a.output)
    else:
        cmd=['ffmpeg','-hide_banner','-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(a.fps),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(a.output)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            try:
                for i in range(6*a.fps):
                    proc.stdin.write(render(i/a.fps).tobytes())
                    if i%24==23:print(f'Frames {i+1}/{6*a.fps}; {time.monotonic()-then:.1f}s',flush=True)
            finally:proc.stdin.close()
            if proc.wait():raise RuntimeError('encoder failed')
    print(f'Completed {time.monotonic()-then:.2f}s',flush=True)
if __name__=='__main__':main()
