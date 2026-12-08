import asyncio
from app import content


def test_repeat_starts_on_dec7_without_overwriting_personal_days(monkeypatch):
    def field(x):
        if isinstance(x, dict): return {'mapValue': {'fields': {k: field(v) for k,v in x.items()}}}
        if isinstance(x, list): return {'arrayValue': {'values': list(map(field,x))}}
        if isinstance(x, bool): return {'booleanValue': x}
        if isinstance(x, int): return {'integerValue': str(x)}
        return {'stringValue': x}
    docs = {'user_profiles/'+content.config.CID+':user': {'aplan':'plan'}, 'plans/plan': {'startDate':'20260917','data':{'w12':{'d4':{'wo':['old']},'d6':{'wo':['rest']}}}, 'wom2': {'kit':[{'s':67,'d':14,'o':4,'self':True},{'s':81,'d':2,'o':0,'self':True}]}}, 'companies/'+content.config.CID+'/schedules/kit': {'data':{'w1':{'d1':{'wo':['day1']},'d2':{'wo':['day2']},'d3':{'wo':['day3']}}}}}
    async def get(c,path,token): return field(docs[path])['mapValue']
    async def workout(c,wid,token): return {'id':wid}
    monkeypatch.setattr(content,'_fs_get',get); monkeypatch.setattr(content,'_fetch_workout',workout)
    result=asyncio.run(content.build_content('token','user'))
    days={(w['week'],d['day']):[v['id'] for v in d['videos']] for w in result['calendar'] for d in w['days']}
    assert days == {('w12','d4'):['old'], ('w12','d5'):['day1']}
