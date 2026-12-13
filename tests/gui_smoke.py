"""Run under desktop or Xvfb; verifies initial render and basic signed-in screens."""
import sys,tempfile,tkinter as tk
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from services.inventory import Inventory
from ui.app import App
with tempfile.TemporaryDirectory() as tmp:
    s=Inventory(Path(tmp)); root=tk.Tk(); app=App(root,s); root.update(); s.create_user('admin','Test Admin','Admin','testPass123'); assert s.login('admin','testPass123'); app.dashboard(); root.update(); assert len(app.grid.get_children())==4; app.query.set('digital'); root.after(100,root.quit); root.mainloop(); assert len(app.grid.get_children())==1; app.grid.selection_set(app.grid.get_children()[0]); app.details(); root.update(); app.login_screen(); root.update(); root.destroy(); s.close()
print('GUI smoke passed: login setup screen, dashboard, live filtering, details, sign-out.')
