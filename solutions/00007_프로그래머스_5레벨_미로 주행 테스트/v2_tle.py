# 미로 주행 테스트 — V2 / 실패 영역 합집합의 중복 제거
# 구현: AI 활용
# 사용자 착안: 지도 밖 영역을 역산하여 차감하고, 겹친 좌표는 한 번만 제외. 원의 겹침을 구조적으로 연상했으나 실제 원으로 근사하지 않는다.
# AI 구체화: 변환 직사각형의 시작·종료 이벤트와 커버 횟수, 홀짝별 좌표 개수·합을 활용한 누적 계산.
# 시간 초과; 다른 풀이 검토에서 동일한 결과 영역과 계산량 최적화 문제를 구분하였다.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

from array import array
from bisect import bisect_left

# 성공 조건의 교집합과 실패 조건의 제외 영역을 구성한다. 좌표변환 후에도 지도 경계 및 정수점의 홀짝 조건이 필요하다.
def solution(n,m,tests):
    ulo,uhi=0,n+m
    vlo,vhi=-m,n
    neg=[]
    for x,y,d,f in tests:
        u=x+y;v=x-y
        if f:
            ulo=max(ulo,u-d);uhi=min(uhi,u+d)
            vlo=max(vlo,v-d);vhi=min(vhi,v+d)
        else:
            neg.append((u-d,u+d,v-d,v+d))
    if ulo>uhi or vlo>vhi:return 0
    events=[]; ys={vlo,vhi+1}
    for a,b,c,d in neg:
        a=max(a,ulo);b=min(b,uhi);c=max(c,vlo);d=min(d,vhi)
        if a<=b and c<=d:
            events.append((a,1,c,d+1));events.append((b+1,-1,c,d+1))
            ys.add(c);ys.add(d+1)
    coords=sorted(ys); size=len(coords)-1
    cover=array("i",[0])*(size*4+8)
    ce=array("q",[0])*(size*4+8);co=array("q",[0])*(size*4+8)
    se=array("q",[0])*(size*4+8);so=array("q",[0])*(size*4+8)
    def base(l,r):
        first=l+(l&1) # 짝수
        c0=max(0,(r-first+1)//2);s0=c0*(first+c0-1)
        first=l+(1-(l&1)) # 홀수
        c1=max(0,(r-first+1)//2);s1=c1*(first+c1-1)
        return c0,s0,c1,s1
    def build(k,l,r):
        if l+1==r:
            ce[k],se[k],co[k],so[k]=base(coords[l],coords[r]);return
        mid=(l+r)//2;build(k*2,l,mid);build(k*2+1,mid,r)
        ce[k]=ce[k*2]+ce[k*2+1];co[k]=co[k*2]+co[k*2+1]
        se[k]=se[k*2]+se[k*2+1];so[k]=so[k*2]+so[k*2+1]
    build(1,0,size)
    def upd(k,l,r,a,b,delta):
        if a<=l and r<=b:
            cover[k]+=delta
        else:
            mid=(l+r)//2
            if a<mid:upd(k*2,l,mid,a,b,delta)
            if b>mid:upd(k*2+1,mid,r,a,b,delta)
        if cover[k]:ce[k]=co[k]=se[k]=so[k]=0
        elif l+1==r:ce[k],se[k],co[k],so[k]=base(coords[l],coords[r])
        else:
            ce[k]=ce[k*2]+ce[k*2+1];co[k]=co[k*2]+co[k*2+1]
            se[k]=se[k*2]+se[k*2+1];so[k]=so[k*2]+so[k*2+1]
    def qry(k,l,r,a,b):
        if a>=coords[r] or b<=coords[l] or cover[k]:return (0,0,0,0)
        if a<=coords[l] and coords[r]<=b:return ce[k],se[k],co[k],so[k]
        if l+1==r:return base(max(a,coords[l]),min(b,coords[r]))
        mid=(l+r)//2
        if b<=coords[mid]:return qry(k*2,l,mid,a,b)
        if a>=coords[mid]:return qry(k*2+1,mid,r,a,b)
        a0,a1,a2,a3=qry(k*2,l,mid,a,b);b0,b1,b2,b3=qry(k*2+1,mid,r,a,b)
        return a0+b0,a1+b1,a2+b2,a3+b3
    # 현재 V축 트리 상태에서 U 이하의 격자점 누적 개수.
    def F(U):
        if U<0:return 0
        ans=0
        mid=n-m
        for p in (0,1):
            k=U-((U-p)&1)
            if k<0:continue
            def add(lo,hi,kind,sign=0):
                nonlocal ans
                lo=max(lo,vlo);hi=min(hi,vhi)
                if lo>hi:return
                e,es,o,os=qry(1,0,size,lo,hi+1)
                cnt,sm=(e,es) if p==0 else (o,os)
                if kind=='y':ans+=(m+1)*cnt+sign*sm
                elif kind=='x':ans+=(n+1)*cnt+sign*sm
                else:ans+=((k+2)*cnt+sign*sm)//2
            # v <= n-m에서 y<=m 또는 u<=k에 의해 상한 결정.
            q=min(vhi,mid)
            if vlo<=q:
                t=k-2*m
                add(vlo,min(q,t,-1),'y',1)
                add(max(vlo,0),min(q,t),'y')
                add(max(vlo,t+1,-k),min(q,-1,k),'cap',1)
                add(max(vlo,t+1,0),min(q,k),'cap',-1)
            # v > n-m에서 x<=n 또는 u<=k에 의해 상한 결정.
            l=max(vlo,mid+1)
            if l<=vhi:
                t=2*n-k
                add(max(l,-k),min(vhi,t-1,-1),'cap',1)
                add(max(l,0),min(vhi,t-1,k),'cap',-1)
                add(max(l,t),min(vhi,-1),'x')
                add(max(l,t,0),vhi,'x',-1)
        return ans
    events.sort()
    answer=0
    prev=ulo
    i=0
    while i<len(events):
        u=events[i][0]
        if prev<u and (ce[1] or co[1]):
            answer+=F(min(u-1,uhi))-F(prev-1)
        while i<len(events) and events[i][0]==u:
            _,delta,v1,v2=events[i]
            upd(1,0,size,bisect_left(coords,v1),bisect_left(coords,v2),delta)
            i+=1
        prev=u
    if prev<=uhi and (ce[1] or co[1]):answer+=F(uhi)-F(prev-1)
    return answer
