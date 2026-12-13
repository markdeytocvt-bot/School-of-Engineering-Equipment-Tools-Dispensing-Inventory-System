"""EngInventory desktop entry point. OS-level lock prevents a second writer."""
import os,sys,tkinter as tk
from tkinter import messagebox
from pathlib import Path
from services.inventory import Inventory,data_path
from ui.app import App

class InstanceLock:
    def __init__(self,path: Path):
        self.file=open(path,'a+b'); self.file.seek(0); self.file.write(b'0'); self.file.flush(); self.file.seek(0)
        try:
            if os.name=='nt':
                import msvcrt; msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl; fcntl.flock(self.file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError: self.file.close(); raise RuntimeError('EngInventory is already running.')
    def close(self) -> None:
        """Release OS lock by closing the handle; O(1)."""
        self.file.close()

def main() -> None:
    """Launch local desktop app; startup O(n log n)."""
    root=tk.Tk(); root.withdraw(); service=None; lock=None
    try:
        path=data_path(); path.mkdir(parents=True,exist_ok=True); lock=InstanceLock(path/'instance.lock'); service=Inventory(path); App(root,service); root.deiconify(); root.mainloop()
    except Exception as exc:
        if service: service.log.exception('Application failure')
        messagebox.showerror('EngInventory',str(exc),parent=root)
    finally:
        if service: service.close()
        if lock: lock.close()
        try: root.destroy()
        except tk.TclError: pass
if __name__=='__main__': main()
