import json, datetime as dt, random
random.seed(7)
P=[l.split('|') for l in """CSU20000037|Avery|Lindqvist|2004-02-11|CSU-FC|S
CSU20000074|Diego|Archuleta|2005-03-12|CSU-FC|S
CSU20000111|Hana|Yoshida|2006-04-13|CSU-FC|S
CSU20000148|Noah|Begay|2003-05-14|CSU-FC|S
CSU20000185|Priya|Raman|2000-06-15|CSU-FC|S
CSU20000222|Lucas|Ferreira|1967-07-16|CSU-FC|S
CSU20000259|Elena|Vasquez|2006-08-17|CSU-PUE|S
CSU20000296|Marcus|Trujillo|2003-09-18|CSU-PUE|S
CSU20000333|Sofia|Montoya|2004-01-10|CSU-PUE|S
CSU20000370|Jordan|Whitfield|2005-02-11|CSU-GLB|S
CSU20000407|Keisha|Brown|2002-03-12|CSU-GLB|S
CSU20000444|Tom|Okonjo|2003-04-13|CSU-GLB|S
CSU20000481|Margaret|Holloway|1976-05-14|CSU-FC|E
CSU20000518|Rafael|Ortega|1983-06-15|CSU-FC|E
CSU20000555|Ingrid|Sorensen|1990-07-16|CSU-FC|E
CSU20000592|Samuel|Kiplagat|1997-08-17|CSU-FC|E
CSU20000629|Dana|Whitehorse|2004-09-18|CSU-PUE|E
CSU20000666|Victor|Salazar|1971-01-10|CSU-PUE|E""".split('\n')]
DOM={'CSU-FC':'colostate.edu','CSU-PUE':'csupueblo.edu','CSU-GLB':'csuglobal.edu','CSU-SPUR':'csuspur.org','CSUS-SO':'csusystem.edu'}
ZIP={'CSU-FC':'80523','CSU-PUE':'81001','CSU-GLB':'80112','CSU-SPUR':'80216','CSUS-SO':'80202'}
STEW={'CSU-FC':'ftcollins.steward','CSU-PUE':'pueblo.steward','CSU-GLB':'global.steward','CSU-SPUR':'spur.steward','CSUS-SO':'csusystem.steward'}
def sysof(c,k): return 'CSU_HR' if k=='E' else ('CSUG_SIS' if c=='CSU-GLB' else 'CSU_SIS')
def T(d): return d.strftime('%Y-%m-%dT%H:%M:%S')
base=dt.datetime(2026,12,2,8,0)
SR,CASES,EV,PUB=[],[],[],[]
ev_n=[0]; pub_n=[0]
def ev(t,src,guid,case,stage,atype,actor,out,campus,detail):
    ev_n[0]+=1; i='EV-CSU-%04d'%ev_n[0]
    EV.append(dict(eventId=i,occurredAt=T(t),sourceRecord=src,person=guid,reconciliationCase=case,stage=stage,actorType=atype,actor=actor,outcome=out,campus=campus,detail=detail)); return i
def rec(local,sysc,campus,t,f,l,dob,hint,stage,outcome,score,rule,guid,nxt,wait,last):
    sid=sysc+'|'+local
    SR.append(dict(sourceRecordId=sid,sourceSystem=sysc,campus=campus,localId=local,receivedAt=T(t),firstName=f,lastName=l,dateOfBirth=dob,
      email=(f[0]+l).lower()+'@'+DOM[campus],postalCode=ZIP[campus],affiliationHint=hint,stage=stage,outcome=outcome,matchScore=score,matchedRule=rule,person=guid,nextAction=nxt,waitingOn=wait,lastEventAt=T(last)))
    return sid
fails={6:('CAMPUS_DIR','Blocked by policy: FERPA directory block, directory feed not allowed'),14:('ORACLE_IAM','IAM-409: NetID already assigned to another identity')}
# 18 auto-matched updates
for i,(g,f,l,dob,c,k) in enumerate(P):
    t=base+dt.timedelta(hours=7*i+random.randint(0,90)/60)
    sysc=sysof(c,k); local=('8'+g[-6:]) if k=='S' else ('HR'+g[-5:])
    hint=random.choice(['UGRAD','UGRAD','GRAD']) if k=='S' else random.choice(['STAFF','STAFF','FACULTY'])
    t1=t+dt.timedelta(minutes=1);t2=t+dt.timedelta(minutes=2);t3=t+dt.timedelta(minutes=3);t4=t+dt.timedelta(minutes=4);t5=t+dt.timedelta(minutes=6)
    failed=i in fails
    sid=rec(local,sysc,c,t,f,l,dob,hint,'Published','Auto-matched',100 if i%3 else 96,'R1 Same source key' if i%3 else 'R2 Email + DOB',g,
            'Fix the downstream feed' if failed else 'None: delivered', STEW[c] if failed else '', t5)
    ev(t,sid,None,None,'Received','Integration','Boomi','Success',c,'Sample: record received from '+sysc)
    ev(t1,sid,None,None,'Validated','System','EBX validation','Success',c,'Required fields present')
    ev(t2,sid,g,None,'Matched','System','EBX match and merge','Success',c,'Matched to golden record '+g)
    ev(t3,sid,g,None,'Mastered','System','EBX','Success',c,'Golden record updated')
    e5=ev(t4,sid,g,None,'Published','Integration','Boomi','Success',c,'Sent to downstream systems')
    pub_n[0]+=1
    if failed:
        ds,msg=fails[i]
        ev(t5,sid,g,None,'Failed','Integration',ds,'Failure',c,msg)
        PUB.append(dict(publicationId='PUB-CSU-%03d'%pub_n[0],person=g,downstreamSystem=ds,changeType='Update',status='Failed',sentAt=T(t4),attempts=3,errorMessage=msg,triggeringEvent=e5))
    else:
        ev(t5,sid,g,None,'Acknowledged','Integration','ORACLE_IAM','Success',c,'Acknowledged by Oracle IAM')
        PUB.append(dict(publicationId='PUB-CSU-%03d'%pub_n[0],person=g,downstreamSystem='ORACLE_IAM',changeType='Update',status='Acknowledged',sentAt=T(t4),acknowledgedAt=T(t5),attempts=1,triggeringEvent=e5))
# exceptions with cases
cn=[500]
def case(sid,cand,ctype,rc,prio,campus,tier,status,who,opened,hours,score,evidence):
    cn[0]+=1; cid='RC-2026-0%d'%cn[0]
    CASES.append(dict(caseId=cid,sourceRecord=sid,candidatePerson=cand,caseType=ctype,reasonCode=rc,priority=prio,owningCampus=campus,tier=tier,status=status,assignedTo=who,openedAt=T(opened),dueAt=T(opened+dt.timedelta(hours=hours)),matchScore=score,evidence=evidence)); return cid
X=[ # local,sys,campus,first,last,dob,hint,score,cand,type,rc,prio,tier,status,who,hoursdue,when
 ('80911234','CSU_SIS','CSU-FC','Hannah','Yoshida','2006-04-13','UGRAD',86,'CSU20000111','Potential duplicate','M01','Medium','Campus','Open','',24,dt.datetime(2026,12,4,9,20)),
 ('80922871','CSU_SIS','CSU-PUE','Marcos','Trujillo','2003-09-18','UGRAD',81,'CSU20000296','Potential duplicate','M03','Low','Campus','Assigned','pueblo.steward',24,dt.datetime(2026,12,5,14,5)),
 ('G-4410287','CSUG_SIS','CSU-GLB','Priya','Raman','2000-06-15','GRAD',88,'CSU20000185','Cross-campus conflict','M02','High','Enterprise','Escalated','csusystem.steward',48,dt.datetime(2026,12,6,11,40)),
 ('80934410','CSU_SIS','CSU-FC','Noah','Begaye','2003-05-14','GRAD',78,'CSU20000148','Potential duplicate','M01','Medium','Campus','Assigned','ftcollins.steward',24,dt.datetime(2026,12,7,16,30)),
]
for (local,sysc,c,f,l,dob,hint,score,cand,ctype,rc,prio,tier,status,who,hrs,t) in X:
    t1=t+dt.timedelta(minutes=1);t2=t+dt.timedelta(minutes=3);t3=t+dt.timedelta(minutes=40)
    wait='CSU System stewards' if tier=='Enterprise' else (STEW[c] if who else c.replace('CSU-','')+' steward')
    sid=rec(local,sysc,c,t,f,l,dob,hint,'Exception','Potential match',score,'R3 Name + DOB (fuzzy)',None,'Enterprise steward decision' if tier=='Enterprise' else 'Campus steward decision',wait,t3 if who else t2)
    cid=case(sid,cand,ctype,rc,prio,c,tier,status,who or None,t2,hrs,score,'Sample: same date of birth, name differs by one letter from golden record '+cand)
    ev(t,sid,None,None,'Received','Integration','Boomi','Success',c,'Sample: record received from '+sysc)
    ev(t1,sid,None,None,'Validated','System','EBX validation','Success',c,'Required fields present')
    ev(t2,sid,None,cid,'Exception raised','System','EBX match and merge','Warning',c,'Score %d is between the auto-merge and no-match thresholds'%score)
    if status=='Assigned': ev(t3,sid,None,cid,'Assigned','Steward',who,'Info',c,'Taken by '+who)
    if status=='Escalated': ev(t3,sid,None,cid,'Escalated','Steward','global.steward','Warning',c,'Same person studies at CSU Global and Fort Collins: enterprise decision')
# validation failure
t=dt.datetime(2026,12,7,10,10); c='CSUS-SO'
sid=rec('HR40877','CSU_HR',c,t,'Ruth','Abernathy','1969-11-02','STAFF','Exception','Validation failed',None,None,None,'Supply the missing date of birth','csusystem.steward',t+dt.timedelta(minutes=1))
SR[-1]['stage']='Exception';SR[-1]['outcome']='Validation failed';SR[-1]['dateOfBirth']=None
cid=case(sid,None,'Missing required data','Q01','Low',c,'Campus','Open',None,t+dt.timedelta(minutes=1),72,None,'Sample: date of birth missing in the HR feed')
ev(t,sid,None,None,'Received','Integration','Boomi','Success',c,'Sample: record received from CSU_HR')
ev(t+dt.timedelta(minutes=1),sid,None,cid,'Failed','System','EBX validation','Failure',c,'Date of birth is mandatory for a new identity')
# publication failure case for the FERPA block one
g=P[6][0]; sidf=[s['sourceRecordId'] for s in SR if s['person']==g][0]
case(sidf,g,'Publication failure','P02','Critical','CSU-PUE','Campus','Open',None,dt.datetime(2026,12,3,15,30),24,100,'Sample: directory feed refused because of a FERPA directory block')
# pending
for j,(local,sysc,c,f,l,dob,hint,t) in enumerate([('80955120','CSU_SIS','CSU-FC','Isabel','Cordova','2007-01-22','UGRAD',dt.datetime(2026,12,8,7,45)),
   ('G-4419932','CSUG_SIS','CSU-GLB','Kenji','Matsuda','1994-08-30','GRAD',dt.datetime(2026,12,8,8,10)),
   ('HR40912','CSU_HR','CSU-SPUR','Alana','Redcloud','1988-03-05','STAFF',dt.datetime(2026,12,8,9,2))]):
    sid=rec(local,sysc,c,t,f,l,dob,hint,'Matching','Pending',None,None,None,'Waiting for match & merge','EBX match & merge',t+dt.timedelta(minutes=1))
    ev(t,sid,None,None,'Received','Integration','Boomi','Success',c,'Sample: record received from '+sysc)
    ev(t+dt.timedelta(minutes=1),sid,None,None,'Validated','System','EBX validation','Success',c,'Required fields present')
def rows(table,lst): return [dict(table=table,content={k:{'content':v} for k,v in r.items() if v is not None}) for r in lst]
out=rows('SourceRecord',SR)+rows('ReconciliationCase',CASES)+rows('ProcessingEvent',EV)+rows('Publication',PUB)
json.dump(out,open('/home/claude/csuops/csu_ops.json','w'))
print(len(SR),len(CASES),len(EV),len(PUB))
