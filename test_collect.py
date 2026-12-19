from collect import parse,merge,BASE

def check():
    sample='Texas Parks and Wildlife<hr>IFB 802-27-12345 Heat pump repair<br>Bids are due January 5, 2030<hr>IFB 802-27-77777 Road paving'
    rows=parse(sample,BASE)
    assert len(rows)==1 and rows[0]['due']=='2030-01-05'
    assert merge(rows+rows)==rows
    assert merge(rows+[dict(rows[0],due='')])[0]['due']==''
    assert parse(sample.replace('January','Unknown'),BASE)[0]['due']==''

if __name__=='__main__':
    check()

if __name__=='__main__':
    import json, os
    from unittest.mock import patch
    from collect import TRADE,deadline
    from sources import candidates,rss,federal
    sample=b'<rss><channel><item><title>HVAC Austin TX 78701</title><description>Due Date: January 1, 2099</description><link>https://example.org/bid</link></item></channel></rss>'
    rows=list(rss(sample,'School',TRADE,deadline))
    assert candidates(rows,set(),{'78701'})==rows and len(rows)==1
    assert not candidates(rows,set(),{'78702'})
    assert not candidates(rows,{(rows[0]['id'],'2099-01-01')},set())
    assert not candidates([dict(rows[0],due='')],set(),set())
    with patch.dict(os.environ,SAM_API_KEY='sample'):
        payload=dict(totalRecords=1,opportunitiesData=[dict(title='Boiler maintenance',noticeId='xyz',placeOfPerformance=dict(zip='78702-1234'),responseDeadLine='2099-01-02T10:00:00')])
        assert list(federal(TRADE,lambda _:json.dumps(payload)))[0]['zips']==['78702']
