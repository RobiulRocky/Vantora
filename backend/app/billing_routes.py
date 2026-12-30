from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from .db import user_connection
from .security import current_user

router = APIRouter(prefix='/api/v1', tags=['billing'])

class PaymentSubmission(BaseModel):
    amount_bdt: float = Field(gt=0, le=10000000)
    method: str = Field(pattern='^(bank_transfer|bkash_merchant|nagad_merchant|other)$')
    reference: str = Field(min_length=3, max_length=120)
    subscription_id: str | None = None

@router.get('/plans')
def plans(user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        rows=conn.execute('select id,name,monthly_price_bdt,user_limit from public.plans where active=true order by monthly_price_bdt').fetchall()
    return {'items':rows}

@router.get('/workspaces/{company_id}/subscription')
def subscription(company_id: str,user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        member=conn.execute('select 1 from public.company_members where company_id=%s and user_id=%s',(company_id,user_id)).fetchone()
        if not member: raise HTTPException(404,'Workspace not found')
        row=conn.execute("select s.id,s.status,s.started_at,s.current_period_end,p.id as plan_id,p.name,p.monthly_price_bdt,p.user_limit from public.subscriptions s join public.plans p on p.id=s.plan_id where s.company_id=%s order by s.created_at desc limit 1",(company_id,)).fetchone()
    return {'subscription':row}

@router.post('/workspaces/{company_id}/payments',status_code=201)
def submit_payment(company_id: str,payload: PaymentSubmission,user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        member=conn.execute("select role from public.company_members where company_id=%s and user_id=%s",(company_id,user_id)).fetchone()
        if not member: raise HTTPException(404,'Workspace not found')
        if member['role'] not in ('owner','admin'): raise HTTPException(403,'Only owners and admins can submit billing records')
        row=conn.execute("insert into public.payments(company_id,subscription_id,amount_bdt,method,reference,submitted_by) values(%s,%s,%s,%s,%s,%s) returning id,status,amount_bdt,method,reference,created_at",(company_id,payload.subscription_id,payload.amount_bdt,payload.method,payload.reference,user_id)).fetchone()
        conn.execute("insert into public.audit_logs(company_id,actor_user_id,action,target_type,target_id) values(%s,%s,'payment_submitted','payment',%s)",(company_id,user_id,str(row['id'])))
    return row

