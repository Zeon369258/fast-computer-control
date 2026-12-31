# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Remote visible WPS acceptance surface. No existing files or clipboard."""
import tkinter as tk,sys,time,os
from pathlib import Path
from office import Scratch
root=tk.Tk()
root.title('FCC WPS verification')
root.geometry('620x320+650+320')
root.configure(bg='#152338')
state=tk.StringVar(value='WPS ET   /   10 sample rows')
tk.Label(root,textvariable=state,bg='#152338',fg='white',font=('Segoe UI',16)).pack(pady=20)
entry=tk.Entry(root,font=('Segoe UI',16),width=18,justify='center')
entry.pack()
path=Path(sys.argv[1])
def record(s):path.write_text(s,encoding='ascii')
def finish():
    root.destroy()
def verify(*_):
    if entry.get()!='314':return
    entry.configure(state='disabled')
    try:
        s=Scratch()
        try:
            res=s.write([[j,j*314] for j in range(1,11)])
            if res['verified'] and res['cells']==20:
                state.set('WPS ET   /   20 cells verified')
                marker.configure(bg='#19e883')
                record('VERIFIED 20')
        finally:s.close()
    except Exception as e:record(type(e).__name__)
def activate(_):
    entry.focus_force()
    marker.configure(bg='#fda728')
    record('FOCUS')
marker=tk.Label(root,text='Click to check WPS',fg='#102136',bg='#f636b2',font=('Segoe UI',15))
marker.place(x=185,y=169,width=250,height=70)
marker.bind('<Button-1>',activate)
entry.bind('<KeyRelease>',verify)
root.after(600000,finish)
record('READY')
root.mainloop()
