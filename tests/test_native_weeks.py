import asyncio
import pytest
from app import content


def field(x):
    if isinstance(x, dict): return {'mapValue': {'fields': {k: field(v) for k,v in x.items()}}}
    if isinstance(x, list): return {'arrayValue': {'values': list(map(field,x))}}
    if isinstance(x, int): return {'integerValue': str(x)}
    return {'stringValue': x}


@pytest.mark.parametrize('mixed', [False, True])
def test_native_holiday_assignment(monkeypatch, mixed):
    workouts = [f'class{i}' for i in range(1,7)]
    schedule = {'w1': {f'd{i}': {'wo':[wid]} for i,wid in enumerate(workouts+['rest'],1)}}
    plan = {'startDate':'20261210','wom':{'challenge':[{'s':1}]},'weeks':['next','first']}
    if mixed:
        plan.update(wom2={'challenge':[{'title':'Holiday'}]},data={'w1':{'d2':{'wo':['class1']}}})
    docs = {'user_profiles/'+content.config.CID+':test': {'aplan':'plan', 'profile':{'name':'Example'}}, 'plans/plan':plan,
            'companies/'+content.config.CID+'/schedules/challenge':{'title':'Holiday','data':schedule},
            'plans/plan/weeks/first':{'offset':0,'data':{f'd{i}':{'wa':[wid]} for i,wid in enumerate(workouts,2)}},
            'plans/plan/weeks/next':{'offset':7,'data':{'d1':{'wa':['rest']}}}}
    async def get(c,path,token): return field(docs[path])['mapValue']
    async def workout(c,wid,token): return {'id':wid}
    monkeypatch.setattr(content,'_fs_get',get)
    monkeypatch.setattr(content,'_fetch_workout',workout)
    result=asyncio.run(content.build_content('token','test'))
    assert result['name'] == 'Example'
    assert [(p['title'], p['count']) for p in result['programs']] == [('Holiday',6)]
    assert [(w['week'],d['day'],[v['id'] for v in d['videos']]) for w in result['calendar'] for d in w['days']] == [('w1',f'd{i}',[wid]) for i,wid in enumerate(workouts,2)]
