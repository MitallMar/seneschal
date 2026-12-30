"""Adapt the project multiview template for one fixed orthographic plate."""
import json
import sys
import uuid
from pathlib import Path
import hashlib

sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'comfy/pixal_orc'))
import workflow

SHEET='bdee0734711a93d190a4b5834dc6dcdc91ff9cbb804b0f4cd05f9783784bd90d'

def make(root,template,mode,job,structure_seed=None):
    assert job.isidentifier() and mode in ['views','shape','pbr']
    target=root/job
    target.mkdir(exist_ok=False)
    assert hashlib.sha256((root/'input/Trident.png').read_bytes()).hexdigest()==SHEET
    g,api=workflow.build(template,mode,3.)
    g['id']=str(uuid.uuid5(uuid.NAMESPACE_URL,'Trident03/'+job))
    nodes={n['id']:n for n in g['nodes']}
    def set_widget(i,k,v):
        n=nodes[i]
        index=list(n['widgets_values_named']).index(k)
        n['widgets_values'][index]=n['widgets_values_named'][k]=api[str(i)]['inputs'][k]=v
    if mode=='views':
        # The painting is 1254 square. Use built-in quadrant extraction in the local graph.
        import copy
        sheet=copy.deepcopy(nodes[338])
        sheet.update(id=501,pos=[-3530,410],title='Трезубец · четыре вида')
        nodes[501]=sheet
        api['501']=copy.deepcopy(api['338'])
        set_widget(501,'image','Trident.png')
        sheet['outputs'][0]['links']=[]
        sheet['order']=0
        for n in g['nodes']:
            n['order']+=1
        g['nodes'].insert(0,sheet)
        for q,(i,save,name,_) in enumerate(workflow.VIEWS):
            link=2010+q
            crop=dict(x=(q%2)*627,y=(q//2)*627,width=627,height=627)
            g['links'].append([link,501,0,i,0,'IMAGE'])
            sheet['outputs'][0]['links'].append(link)
            props={'Node name for S&R':'ImageCropV2'}
            nodes[i].update(type='ImageCropV2',inputs=[dict(name='image',type='IMAGE',link=link)],
                outputs=[nodes[i]['outputs'][0]],widgets_values_named=dict(crop_region=crop,**crop),
                widgets_values=[crop,*crop.values()],properties=props)
            api[str(i)]=dict(class_type='ImageCropV2',inputs=dict(image=['501',0],crop_region=crop))
            set_widget([312,349,350,352][q],'pad_factor',[1.51,1.12,1.50,1.13][q])
            set_widget(save,'filename_prefix',job+'/'+name[:-4])
        g['last_node_id']=501
        g['last_link_id']=2013
    else:
        # Use precisely the four inspected normalized outputs, no second segmentation.
        keep=set()
        for i,save,name,_ in workflow.VIEWS:
            assert (root/'input'/name).is_file()
            set_widget(i,'image',name)
            for x in api['324']['inputs'].values():
                if x==[str(save),0]:x[0]=str(i)
            for edge in g['links']:
                if edge[1]==save and edge[3]==324:edge[1]=i
        def visit(i):
            keep.add(int(i))
            for x in api[str(i)]['inputs'].values():
                if isinstance(x,list) and len(x)==2 and str(x[0]) in api and int(x[0]) not in keep:
                    visit(x[0])
        visit(380)
        if mode=='pbr':
            visit(372)
            set_widget(372,'filename_prefix',job+'/Trident_PBR')
        set_widget(380,'filename_prefix',job+'/Trident_Shape')
        api={i:v for i,v in api.items() if int(i) in keep}
        g['nodes']=[n for n in g['nodes'] if n['id'] in keep]
        g['links']=[l for l in g['links'] if l[1] in keep and l[3] in keep]
        for n in g['nodes']:
            for slot,out in enumerate(n['outputs']):
                out['links']=[e[0] for e in g['links'] if e[1:3]==[n['id'],slot]] or None
        if structure_seed is not None:
            set_widget(3,'seed',int(structure_seed))
    for part,obj in [('graph',g),('api',api)]:
        (target/(part+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
    print(mode,job,len(api),'nodes')

if __name__=='__main__':
    make(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
