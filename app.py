import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from pathlib import Path
from simulator import BatteryConfig, simulate, write_csv
ROOT=Path(__file__).resolve().parent
class BatteryApp(tk.Tk):
 def __init__(self):
  super().__init__(); self.title('Quantum Battery Lab | 충·방전 시뮬레이터'); self.geometry('1180x850'); self.minsize(960,730); self.configure(bg='#0b1120'); self.rows=[]; self.vars={}; self.style(); self.layout(); self.load_demo(); self.run_simulation()
 def style(self):
  s=ttk.Style(self); s.theme_use('clam'); s.configure('TFrame',background='#0b1120'); s.configure('Panel.TFrame',background='#121c30'); s.configure('TLabel',background='#0b1120',foreground='#e5edf8',font=('Segoe UI',10)); s.configure('Panel.TLabel',background='#121c30',foreground='#e5edf8',font=('Segoe UI',10)); s.configure('Title.TLabel',font=('Segoe UI',22,'bold'),foreground='#f8fafc'); s.configure('Sub.TLabel',foreground='#9fb0c8'); s.configure('Metric.TLabel',background='#121c30',foreground='#38d6c1',font=('Segoe UI',18,'bold')); s.configure('TButton',font=('Segoe UI',10,'bold'),padding=5); s.configure('Accent.TButton',background='#16b8a6',foreground='#06121a'); s.map('Accent.TButton',background=[('active','#5be1cd')]); s.configure('TEntry',fieldbackground='#0b1424',foreground='#f1f5f9',insertcolor='#fff')
 def layout(self):
  top=ttk.Frame(self,padding=(22,20,22,10)); top.pack(fill='x'); ttk.Label(top,text='QUANTUM BATTERY LAB',foreground='#38d6c1',font=('Segoe UI',9,'bold')).pack(anchor='w'); ttk.Label(top,text='양자배터리 충·방전 테스트 시뮬레이터',style='Title.TLabel').pack(anchor='w',pady=(3,2)); ttk.Label(top,text='가상 등가회로 모델 · 입력 프로파일로 SOC, 단자전압, 온도를 추적합니다',style='Sub.TLabel').pack(anchor='w')
  main=ttk.Frame(self,padding=(22,10,22,18)); main.pack(fill='both',expand=True); left=ttk.Frame(main,style='Panel.TFrame',padding=16); left.pack(side='left',fill='y'); ttk.Label(left,text='실험 조건',style='Panel.TLabel',font=('Segoe UI',13,'bold')).pack(anchor='w',pady=(0,10))
  fields=[('capacity_ah','정격 용량 (Ah)','5.0'),('charge_current_a','충전 전류 (A)','2.0'),('discharge_current_a','방전 전류 (A)','2.0'),('soc_min','SOC 하한 (%)','10'),('soc_max','SOC 상한 (%)','95'),('internal_resistance_ohm','내부 저항 (Ω)','0.04'),('ambient_c','주변 온도 (°C)','25'),('thermal_capacity_j_per_c','열용량 (J/°C)','900'),('thermal_conductance_w_per_c','열전도도 (W/°C)','1.5'),('cycles','반복 사이클','2'),('step_minutes','계산 간격 (분)','1')]
  for key,label,default in fields:
   ttk.Label(left,text=label,style='Panel.TLabel').pack(anchor='w',pady=(2,0)); self.vars[key]=tk.StringVar(value=default); ttk.Entry(left,textvariable=self.vars[key],width=21).pack(anchor='w')
  ttk.Button(left,text='시뮬레이션 실행',style='Accent.TButton',command=self.run_simulation).pack(fill='x',pady=(18,7)); ttk.Button(left,text='CSV 결과 저장',command=self.save_csv).pack(fill='x'); ttk.Label(left,text='모델 가정: 단순 OCV–R 등가회로\n실제 특허 성능 검증용이 아닙니다.',style='Panel.TLabel',foreground='#f5bf68',wraplength=210,justify='left').pack(anchor='w',pady=(18,0))
  right=ttk.Frame(main); right.pack(side='left',fill='both',expand=True,padx=(18,0)); cards=ttk.Frame(right); cards.pack(fill='x',pady=(0,12)); self.metrics={}
  for k,title in [('duration','총 시뮬레이션'),('energy','충전 에너지'),('temp','최고 온도')]:
   card=ttk.Frame(cards,style='Panel.TFrame',padding=12); card.pack(side='left',fill='x',expand=True,padx=(0,9)); ttk.Label(card,text=title,style='Panel.TLabel').pack(anchor='w'); self.metrics[k]=ttk.Label(card,text='—',style='Metric.TLabel'); self.metrics[k].pack(anchor='w',pady=(4,0))
  plot=tk.Frame(right,bg='#121c30',highlightbackground='#263650',highlightthickness=1); plot.pack(fill='both',expand=True); self.canvas=tk.Canvas(plot,bg='#121c30',highlightthickness=0); self.canvas.pack(fill='both',expand=True,padx=10,pady=10); self.canvas.bind('<Configure>',lambda _e:self.draw_plot()); self.status=ttk.Label(right,text='준비됨',style='Sub.TLabel'); self.status.pack(anchor='w',pady=(8,0))
 def load_demo(self):
  cfg=BatteryConfig.from_json(ROOT/'data'/'sample_config.json')
  for k,val in vars(cfg).items(): self.vars[k].set(str(val*100 if k in ('soc_min','soc_max') else val))
 def _config(self):
  v={k:float(x.get()) for k,x in self.vars.items()}; v['soc_min']/=100; v['soc_max']/=100; v['cycles']=int(v['cycles']); cfg=BatteryConfig(**v); cfg.validate(); return cfg
 def run_simulation(self):
  try:
   cfg=self._config(); self.rows=simulate(cfg); energy=sum(max(0,r['current_a']*r['voltage_v']) for r in self.rows)*cfg.step_minutes/60; self.metrics['duration'].configure(text=f"{self.rows[-1]['time_h']:.1f} h"); self.metrics['energy'].configure(text=f'{energy:.1f} Wh'); self.metrics['temp'].configure(text=f"{max(r['temperature_c'] for r in self.rows):.1f} °C"); self.status.configure(text=f"완료 · {len(self.rows):,}개 계산점 · {cfg.cycles} 사이클"); self.draw_plot()
  except (ValueError,TypeError) as e: messagebox.showerror('입력값 확인',str(e))
 def draw_plot(self):
  if not self.rows:return
  c=self.canvas;c.delete('all');w,h=max(c.winfo_width(),300),max(c.winfo_height(),220);l,r,t,b=60,w-24,28,h-46;c.create_text(l,8,text='SOC (%)  •  terminal voltage (V)',anchor='nw',fill='#9fb0c8',font=('Segoe UI',9))
  for i in range(5):
   y=t+i*(b-t)/4;c.create_line(l,y,r,y,fill='#263650');c.create_text(l-8,y,text=str(100-i*25),anchor='e',fill='#8496b0',font=('Segoe UI',8))
  n=len(self.rows); mv=max(x['voltage_v'] for x in self.rows) or 1
  def xy(i,v,s):return (l+i*(r-l)/max(n-1,1),b-v/s*(b-t))
  for field,color,scale in [('soc_pct','#39d6c1',100),('voltage_v','#6aa8ff',mv*1.15)]:
   pts=[]
   for i,row in enumerate(self.rows):pts.extend(xy(i,row[field],scale))
   if len(pts)>=4:c.create_line(*pts,fill=color,width=2)
  c.create_text(l,h-20,text='0 h',anchor='w',fill='#8496b0',font=('Segoe UI',8));c.create_text(r,h-20,text=f"{self.rows[-1]['time_h']:.1f} h",anchor='e',fill='#8496b0',font=('Segoe UI',8));c.create_line(l,h-8,l+18,h-8,fill='#39d6c1',width=3);c.create_text(l+24,h-8,text='SOC',anchor='w',fill='#dce7f5',font=('Segoe UI',9));c.create_line(l+90,h-8,l+108,h-8,fill='#6aa8ff',width=3);c.create_text(l+114,h-8,text='Voltage',anchor='w',fill='#dce7f5',font=('Segoe UI',9))
 def save_csv(self):
  if not self.rows:return
  target=filedialog.asksaveasfilename(defaultextension='.csv',initialfile=f"battery_run_{datetime.now():%Y%m%d_%H%M%S}.csv",filetypes=[('CSV','*.csv')])
  if target:write_csv(self.rows,target);self.status.configure(text=f'CSV 저장 완료 · {target}')
if __name__=='__main__':BatteryApp().mainloop()


