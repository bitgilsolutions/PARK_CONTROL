import sys, types
class W:
    def __init__(self,*a,**k): self._sel=()
    def __getattr__(self,n):
        if n=="winfo_children": return lambda *a: []
        if n.startswith("winfo_"):
            return (lambda *a: True) if n=="winfo_ismapped" else (lambda *a: 1000 if "width" in n else 700 if "height" in n else 100)
        if n=="selection": return lambda *a: self._sel
        if n=="get_children": return lambda *a: ()
        if n=="exists": return lambda *a: False
        if n=="item": return lambda *a: ("1","A")
        if n=="index": return lambda *a: 0
        return lambda *a,**k: W()
    def __setitem__(self,k,v): pass
class SV:
    def __init__(s,value=""): s.v=value; s.cb=[]
    def get(s): return s.v
    def set(s,x):
        s.v=x
        for c in s.cb: c()
    def trace_add(s,m,f): s.cb.append(lambda: f())
class F:
    def __init__(s,**k): pass
    def measure(s,t): return 10*len(t)
def instalar():
    tk=types.ModuleType("tkinter")
    for n in ("Canvas","Toplevel","Tk","Frame","Label","Button","Text"): setattr(tk,n,type(n,(W,),{}))
    tk.StringVar=SV; tk.TclError=Exception
    font=types.ModuleType("tkinter.font"); font.Font=F
    ttk=types.ModuleType("tkinter.ttk")
    for n in ("Style","Button","Entry","Combobox","Treeview","Scrollbar","Notebook","Progressbar"): setattr(ttk,n,type(n,(W,),{}))
    log=[]
    mb=types.ModuleType("tkinter.messagebox")
    mb.showinfo=lambda *a,**k: log.append(("info",a[1])); mb.showwarning=lambda *a,**k: log.append(("warn",a[1]))
    mb.askyesno=lambda *a,**k: (log.append(("ask",a[1])), True)[1]; mb.showerror=mb.showinfo
    fd=types.ModuleType("tkinter.filedialog"); fd.asksaveasfilename=lambda **k: "/tmp/pc_export.csv"
    sys.modules.update({"tkinter":tk,"tkinter.font":font,"tkinter.ttk":ttk,"tkinter.messagebox":mb,"tkinter.filedialog":fd})
    tk.font=font; tk.ttk=ttk; tk.messagebox=mb; tk.filedialog=fd
    return log
