import pandas as pd, json, re, warnings
from collections import Counter
warnings.filterwarnings('ignore')
U='/mnt/user-data/uploads/'
x=pd.ExcelFile(U+'DISTRIBUCION_DE_SITIOS_WOM.xlsx')
dist=x.parse('DISTRIBUCION'); bdc=x.parse('Base de Datos Completa  WOM'); bs=x.parse('BASE'); nic=x.parse('NIC')
wom=pd.read_html(U+'wom.xls',encoding='utf-8')[0]
K=lambda s:str(s).strip().upper()
for d,c in ((dist,'Site Name'),(bdc,'Site_Name'),(wom,'Site_Name'),(bs,'Sitio'),(nic,'Site Name')): d['_k']=d[c].map(K)
bdc_i=bdc.set_index('_k'); wom_i=wom.set_index('_k'); bs_i=bs.set_index('_k'); dist_i=dist.set_index('_k'); nic_i=nic.drop_duplicates('_k').set_index('_k')
BAD={'','#N/D','#REF!','#N/A','NAN','NONE','NAT'}
def c(v,zero=False):
    if v is None or (isinstance(v,float) and pd.isna(v)): return ''
    if isinstance(v,float) and v==int(v): v=int(v)
    s=str(v).strip()
    if s.upper() in BAD or (zero and s=='0'): return ''
    return s
def num(v):
    s=c(v)
    try: return int(float(s)) if s!='' else None
    except: return None
def coords(s):
    s=c(s); note=''
    if not s: return None,None,''
    p=[t.strip() for t in s.split(',')]
    if len(p)!=2: return None,None,'Coordenadas ilegibles en origen'
    try: la=float(p[0]); lo=float(p[1]); return la,lo,''
    except: pass
    try:
        la=float(p[0]); raw=p[1]; neg=raw.startswith('-'); d=raw.replace('-','').replace('.','')
        lo=float(d[:2]+'.'+d[2:]); lo=-lo if neg else lo
        return la,lo,f'Longitud corregida automáticamente (origen: {raw})'
    except: return None,None,'Coordenadas ilegibles en origen'
rows=[]; fills=Counter()
keys=list(dist['_k'])+[k for k in wom['_k'] if k not in set(dist['_k'])]
for k in keys:
    w=wom_i.loc[k] if k in wom_i.index else None
    b=bdc_i.loc[k] if k in bdc_i.index else None
    s=bs_i.loc[k] if k in bs_i.index else None
    d=dist_i.loc[k] if k in dist_i.index else None
    n=nic_i.loc[k] if k in nic_i.index else None
    notes=[]
    def pick(field_w,field_b=None,zero=False,tag=None,extra=None):
        v=c(w[field_w],zero) if w is not None and field_w else ''
        if v: return v
        if b is not None and field_b:
            v=c(b[field_b],zero)
            if v: fills['BDC '+(tag or field_b)]+=1; return v
        if extra is not None:
            v=c(extra,zero)
            if v: fills['Complemento '+(tag or '')]+=1; return v
        return ''
    r={}
    r['codigo']=c(w['Wom_Site_Code']) if w is not None else c(b['Wom_Site_Code'])
    r['sitio']=c(dist_i.loc[k]['Site Name']) if d is not None else c(w['Site_Name'])
    r['codigo_alt']=c(s['Site Code']) if s is not None else ''
    r['operador']=c(s['WOM / AVANTEL']) if s is not None else ''
    r['tecnologia']=c(s['Tecnología']) if s is not None else ''
    dep=c(w['Department']) if w is not None else ''
    if dep.startswith('Coast') or not dep: dep=c(d['departamento']) if d is not None else (c(b['Department']) if b is not None else '')
    r['departamento']=dep
    mun=c(w['Municipality']) if w is not None else ''
    r['municipio']=mun or (c(d['City']) if d is not None else '') or (c(b['Municipality']) if b is not None else '')
    r['direccion']=c(w['Address'],True) if w is not None else ''
    la,lo,note=coords(w['Localizacion'] if w is not None else '')
    r['lat'],r['lng']=la,lo
    if note: notes.append(note)
    r['zona']=pick('Zona','Zona')
    r['region_huawei']=pick('Region Huawei','Region Huawei')
    r['fm_office']=pick('FM_Office','FM_Office')
    r['tecnico']=c(d['TECNICO']) if d is not None else 'SIN ASIGNAR'
    if d is None: notes.append('Sitio presente en wom.xls pero no en DISTRIBUCION (técnico sin asignar)')
    r['agregador']=num(d['AGREGADOR']) if d is not None else None
    flm=c(w['FME']) if w is not None else ''
    r['flm']=flm
    r['prioridad']=c(w['Prioridad']) if w is not None else ''
    r['torrero']=pick('torrero','torrero')
    r['cod_torrero']=pick('codigo_torrero','codigo_torrero',True)
    r['acceso_especial']=pick('Sitios de Acceso Especial por el Torrero','Sitios de Acceso Especial por el Torrero')
    r['tipo_sitio']=c(b['TIPO']) if b is not None else ''
    r['tipo_tx']=pick('Tipo_Tx','Tipo_Tx')
    r['tipo_energia']=pick('Tipo de Energía','Tipo de Energía')
    r['vendor']=c(w['VENDOR']) if w is not None else ''
    r['capa']=c(w['CAPA']) if w is not None else ''
    r['bb']=num(w['BB']) if w is not None else None
    r['dependencias']=num(w['DEPENDENCIAS']) if w is not None else None
    r['cmdb_ows']=c(w['CMDB OWS?']) if w is not None else ''
    v=pick('NIC (No. De Cuenta','NIC (No. De Cuenta',tag='NIC')
    if not v and n is not None and c(n['NIC']): v=c(n['NIC']); fills['Hoja NIC → NIC']+=1
    if not v and s is not None and c(s['NIC']): v=c(s['NIC']); fills['Hoja BASE → NIC']+=1
    r['nic']=v
    e=pick('Electrificadora','Electrificadora')
    if not e and n is not None and c(n['ELECTRIFICADORA']): e=c(n['ELECTRIFICADORA']); fills['Hoja NIC → Electrificadora']+=1
    r['electrificadora']=e
    r['estado_sitio']=pick('Estado','Estado')
    r['estado_fm']=c(w['Estado Field Maintenance & Rollout']) if w is not None else ''
    r['estado_rollout']=c(b['Estado Rollout']) if b is not None else ''
    r['estado_pran']=c(b['Estado P-RAN']) if b is not None else ''
    r['obligacion_rf']=c(b['Obligacion RF']) if b is not None else ''
    for kk in ('insp_por','insp_fecha','insp_obs','chk_coord','chk_dir','chk_torrero','chk_energia','chk_nic','chk_acceso'): r[kk]=''
    r['insp_estado']='Pendiente'
    r['nota_consol']=' | '.join(notes)
    rows.append(r)
print(len(rows), fills)
json.dump(rows,open('/home/claude/wom-app/public/sites.json','w'),ensure_ascii=False,separators=(',',':'))
COLS=[('codigo','Código WOM','Identificación'),('sitio','Sitio','Identificación'),('codigo_alt','Código alterno','Identificación'),('operador','WOM / Avantel','Identificación'),('tecnologia','Tecnología','Identificación'),
('departamento','Departamento','Ubicación'),('municipio','Municipio','Ubicación'),('direccion','Dirección','Ubicación'),('lat','Latitud','Ubicación'),('lng','Longitud','Ubicación'),('zona','Zona','Ubicación'),('region_huawei','Región Huawei','Ubicación'),('fm_office','FM Office','Ubicación'),
('tecnico','Técnico','Asignación'),('agregador','Agregador','Asignación'),('flm','FLM','Asignación'),('prioridad','Prioridad','Asignación'),
('torrero','Torrero','Infraestructura'),('cod_torrero','Código torrero','Infraestructura'),('acceso_especial','Acceso especial','Infraestructura'),('tipo_sitio','Tipo de sitio','Infraestructura'),('tipo_tx','Tipo Tx','Infraestructura'),('tipo_energia','Tipo de energía','Infraestructura'),('vendor','Vendor','Infraestructura'),('capa','CAPA','Infraestructura'),('bb','BB','Infraestructura'),('dependencias','Dependencias','Infraestructura'),('cmdb_ows','CMDB OWS','Infraestructura'),
('nic','NIC','Energía'),('electrificadora','Electrificadora','Energía'),
('estado_sitio','Estado del sitio','Estados'),('estado_fm','Estado FM & Rollout','Estados'),('estado_rollout','Estado Rollout','Estados'),('estado_pran','Estado P-RAN','Estados'),('obligacion_rf','Obligación RF','Estados'),
('insp_estado','Estado inspección','Inspección'),('insp_por','Verificado por','Inspección'),('insp_fecha','Fecha verificación','Inspección'),('insp_obs','Observaciones','Inspección'),
('chk_coord','✔ Coordenadas','Inspección'),('chk_dir','✔ Dirección','Inspección'),('chk_torrero','✔ Torrero','Inspección'),('chk_energia','✔ Energía','Inspección'),('chk_nic','✔ NIC','Inspección'),('chk_acceso','✔ Acceso','Inspección'),
('nota_consol','Notas de consolidación','Inspección')]
open('/home/claude/wom-app/src/columns.js','w').write('export const COLUMNS = '+json.dumps([{'key':a,'label':b,'group':g} for a,b,g in COLS],ensure_ascii=False,indent=1)+';\n')
# Excel
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
wb=Workbook(); ws=wb.active; ws.title='SITIOS'
ws.append([l for _,l,_ in COLS])
for r in rows: ws.append([r[k] if r[k] is not None else '' for k,_,_ in COLS])
hf=PatternFill('solid',fgColor='5A2483'); ins=PatternFill('solid',fgColor='3E1051')
for i,(k,l,g) in enumerate(COLS,1):
    c_=ws.cell(1,i); c_.font=Font(name='Arial',bold=True,color='FFFFFF',size=10); c_.fill=ins if g=='Inspección' else hf; c_.alignment=Alignment(vertical='center',wrap_text=True)
    ws.column_dimensions[get_column_letter(i)].width=max(12,min(40,len(l)+4)) if k not in('sitio','direccion','electrificadora','insp_obs','nota_consol') else 34
ws.row_dimensions[1].height=30; ws.freeze_panes='C2'; ws.auto_filter.ref=ws.dimensions
for row in ws.iter_rows(min_row=2):
    for c_ in row: c_.font=Font(name='Arial',size=10)
n=wb.create_sheet('NOTAS'); L=[['Consolidación de sitios WOM'],[''],
['Base','DISTRIBUCION (1.016 sitios con técnico y agregador). Se le añadió la información de wom.xls (1.026 sitios).'],
['Fuente más completa','wom.xls: trae coordenadas, dirección, FLM, CAPA, vendor, BB y dependencias, que no están en DISTRIBUCION. Cubre los 1.016 sitios de DISTRIBUCION y 10 más.'],
['Complementos','Hoja "Base de Datos Completa WOM": estado rollout, P-RAN, obligación RF, tipo de sitio y huecos de NIC/electrificadora/torrero. Hojas NIC y BASE: NIC, tecnología, operador y código alterno.'],
['Sitios agregados','10 sitios que solo están en wom.xls quedan con técnico "SIN ASIGNAR".'],
['Limpieza','#N/D, #REF! y 0 en texto se dejaron vacíos. Dos longitudes mal formateadas (ej. -7.421.225) se corrigieron y quedan anotadas en "Notas de consolidación".'],
['Inspección','Las columnas de Estado inspección y casillas ✔ arrancan vacías/"Pendiente"; se completan desde la app.'],['',''],['Datos rellenados desde otras fuentes','']]
for r in L: n.append(r)
for k_,v_ in sorted(fills.items()): n.append([k_,v_])
n.column_dimensions['A'].width=36; n.column_dimensions['B'].width=120; n['A1'].font=Font(name='Arial',bold=True,size=14,color='5A2483')
wb.save('/mnt/user-data/outputs/WOM_SITIOS_CONSOLIDADO.xlsx')
print('ok', sum(1 for r in rows if r['lat'] is None),'sin coords;', sum(1 for r in rows if r['nota_consol']),'con notas')
