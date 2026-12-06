"""Configurable lumped-parameter battery model for conceptual studies."""
from dataclasses import dataclass
import csv, json
from pathlib import Path
from typing import Any
@dataclass
class BatteryConfig:
    capacity_ah: float=5.0; charge_current_a: float=2.0; discharge_current_a: float=2.0
    soc_min: float=0.10; soc_max: float=0.95; internal_resistance_ohm: float=0.04
    ambient_c: float=25.0; thermal_capacity_j_per_c: float=900.0
    thermal_conductance_w_per_c: float=1.5; cycles: int=2; step_minutes: float=1.0
    @classmethod
    def from_json(cls,path): return cls(**json.loads(Path(path).read_text(encoding='utf-8-sig')))
    def validate(self):
        if self.capacity_ah<=0: raise ValueError('용량은 0보다 커야 합니다.')
        if self.charge_current_a<=0 or self.discharge_current_a<=0: raise ValueError('전류 크기는 0보다 커야 합니다.')
        if not 0<=self.soc_min<self.soc_max<=1: raise ValueError('SOC는 0≤하한<상한≤1이어야 합니다.')
        if self.internal_resistance_ohm<0: raise ValueError('내부저항은 음수일 수 없습니다.')
        if self.thermal_capacity_j_per_c<=0 or self.thermal_conductance_w_per_c<0: raise ValueError('열 파라미터를 확인하세요.')
        if not 1<=self.cycles<=100: raise ValueError('사이클 수는 1~100입니다.')
        if not .05<=self.step_minutes<=60: raise ValueError('시간 간격은 0.05~60분입니다.')
def simulate(config: BatteryConfig)->list[dict[str,Any]]:
    """Euler integration; positive current charges and negative discharges."""
    config.validate(); dt=config.step_minutes*60; soc=config.soc_min; temp=config.ambient_c
    time_h=0.; phase='charge'; cycle=1; rows=[]
    while cycle<=config.cycles:
        current=config.charge_current_a if phase=='charge' else -config.discharge_current_a
        voc=3.0+1.2*soc; voltage=max(0.,voc+current*config.internal_resistance_ohm)
        rows.append(dict(time_h=round(time_h,5),cycle=cycle,phase=phase,current_a=round(current,4),soc_pct=round(soc*100,4),voltage_v=round(voltage,4),temperature_c=round(temp,4)))
        heat=current*current*config.internal_resistance_ohm
        temp+=(heat-config.thermal_conductance_w_per_c*(temp-config.ambient_c))*dt/config.thermal_capacity_j_per_c
        soc+=current*(dt/3600)/config.capacity_ah*(.96 if current>0 else .94); time_h+=dt/3600
        if phase=='charge' and soc>=config.soc_max: soc=config.soc_max; phase='discharge'
        elif phase=='discharge' and soc<=config.soc_min: soc=config.soc_min; phase='charge'; cycle+=1
    return rows
def write_csv(rows,path):
    if not rows: raise ValueError('저장할 시뮬레이션 결과가 없습니다.')
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
