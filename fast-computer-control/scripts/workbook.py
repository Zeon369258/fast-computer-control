# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Only an isolated WPS scratch workbook; never touch active documents."""
from native import require,guard
import os,re

def build(job):
    from office import Scratch
    require(set(job)<={'kind','sheets','armed','export'} and job.get('armed') is True,'approval')
    sheets=job.get('sheets')
    require(type(sheets) is list and 1<=len(sheets)<=10,'sheets')
    names=set()
    for s in sheets:
        require(type(s) is dict and set(s)=={'name','rows'},'sheet')
        name=s['name']
        require(type(name) is str and re.fullmatch(r'[\w ()-]{1,31}',name)
                and name.strip()==name and name.casefold() not in names,'name')
        names.add(name.casefold())
    save=job.get('export',False)
    require(type(save) is bool and (not save or os.getenv('FCC_EXPORT_DIR')),'export disabled')
    scratch=Scratch()
    try:
        require(scratch.owned() and scratch.book.Worksheets.Count==1,'scratch')
        for _ in sheets[1:]:
            guard()
            require(scratch.owned(),'ownership')
            scratch.book.Worksheets.Add()
        require(scratch.book.Worksheets.Count==len(sheets),'sheet count')
        count=0
        for idx,s in enumerate(sheets):
            guard()
            require(scratch.owned(),'ownership')
            scratch.tab=scratch.book.Worksheets(idx+1)
            scratch.previous=scratch.shape=None
            scratch.tab.Name=s['name']
            receipt=scratch.write(s['rows'])
            count+=receipt['cells']
            area=scratch.previous
            area.Font.Name='Microsoft YaHei'
            area.Font.Size=10
            area.VerticalAlignment=-4108
            area.Rows.RowHeight=26
            area.Rows(1).Interior.Color=0x51321B
            area.Rows(1).Font.Color=0xffffff
            area.Rows(1).Font.Bold=True
            area.Rows(1).RowHeight=32
            for i in range(1,area.Columns.Count+1):
                col=area.Columns(i)
                col.AutoFit()
                col.ColumnWidth=min(70,max(14,col.ColumnWidth+3))
            area.WrapText=True
            area.Rows.AutoFit()
            area.Rows(1).RowHeight=32
            require(scratch.tab.Name==s['name'] and scratch.owned(),'sheet state')
        for i,s in enumerate(sheets,1):
            guard()
            rows=s['rows']
            tab=scratch.book.Worksheets(i)
            require(tab.Name==s['name'] and scratch.owned(),'sheet order')
            values=tab.Range(tab.Cells(1,1),tab.Cells(len(rows),len(rows[0]))).Value2
            if len(rows)==len(rows[0])==1:values=((values,),)
            require(tuple(map(tuple,values))==tuple(map(tuple,rows)),'final readback')
        scratch.book.Worksheets(1).Activate()
        out=dict(route='wps-workbook',verified=True,sheets=len(sheets),cells=count)
        if save:out['file']=scratch.export()
        return out
    finally:
        scratch.close()
