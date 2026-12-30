import csv
import hashlib
import io
from datetime import date
from decimal import Decimal, InvalidOperation
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from .db import user_connection
from .security import current_user

router = APIRouter(prefix='/api/v1', tags=['sales'])
MAX_BYTES = 8 * 1024 * 1024
REQUIRED = {'date','region','category','product','units','revenue','gross_profit'}

class InviteMember(BaseModel):
    user_id: str
    role: str = Field(pattern='^(admin|manager|analyst|sales_executive|viewer)$')

@router.post('/sales/import', status_code=201)
async def import_sales(company_id: str, file: UploadFile = File(...), user_id: str = Depends(current_user)):
    if not file.filename or not file.filename.lower().endswith('.csv'):
        raise HTTPException(415, 'Upload a CSV file')
    raw = await file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, 'CSV exceeds the 8 MB limit')
    try:
        text = raw.decode('utf-8-sig')
        reader = csv.DictReader(io.StringIO(text))
        headers = {str(h).strip().lower() for h in (reader.fieldnames or [])}
        if not REQUIRED.issubset(headers):
            raise ValueError('Missing required columns: ' + ', '.join(sorted(REQUIRED - headers)))
        rows = []
        errors = []
        for line_no, item in enumerate(reader, start=2):
            try:
                normalized = {str(k).strip().lower(): (v or '').strip() for k,v in item.items() if k is not None}
                sale_date = date.fromisoformat(normalized['date'])
                units = Decimal(normalized['units'])
                revenue = Decimal(normalized['revenue'])
                profit = Decimal(normalized['gross_profit'])
                if not all(value.is_finite() for value in (units, revenue, profit)):
                    raise ValueError('Numeric fields must contain finite numbers')
                if units < 0 or revenue < 0 or not normalized['product'] or not normalized['region'] or not normalized['category']:
                    raise ValueError('Required text fields cannot be blank; units and revenue must be non-negative')
                source_key = normalized.get('source_key') or hashlib.sha256('|'.join([sale_date.isoformat(), normalized['region'], normalized['category'], normalized['product'], str(units), str(revenue), str(profit)]).encode()).hexdigest()
                rows.append((company_id, source_key, sale_date, normalized['region'], normalized['category'], normalized['product'], units, revenue, profit))
            except (ValueError, InvalidOperation, KeyError) as exc:
                errors.append({'line': line_no, 'error': str(exc)})
        if errors:
            raise HTTPException(422, {'message':'CSV validation failed; no rows imported','errors':errors[:100],'error_count':len(errors)})
        if not rows:
            raise HTTPException(422, 'CSV contains no data rows')
    except UnicodeDecodeError as exc:
        raise HTTPException(422, 'CSV must be UTF-8 encoded') from exc
    with user_connection(user_id) as conn:
        member = conn.execute("select role from public.company_members where company_id=%s and user_id=%s", (company_id,user_id)).fetchone()
        if not member:
            raise HTTPException(404, 'Workspace not found')
        if member['role'] not in ('owner','admin'):
            raise HTTPException(403, 'Your role cannot import sales data')
        inserted = 0
        duplicates = 0
        for row in rows:
            if row[1] is None:
                conn.execute("insert into public.sales_records(company_id,source_key,sale_date,region,category,product_name,units,revenue,gross_profit) values(%s,%s,%s,%s,%s,%s,%s,%s,%s)", row)
                inserted += 1
            else:
                result = conn.execute("insert into public.sales_records(company_id,source_key,sale_date,region,category,product_name,units,revenue,gross_profit) values(%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict(company_id,source_key) do nothing returning id", row).fetchone()
                if result: inserted += 1
                else: duplicates += 1
    return {'status':'completed','rows_read':len(rows),'inserted':inserted,'duplicates_skipped':duplicates}

@router.get('/workspaces/{company_id}/members')
def list_members(company_id: str, user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        if not conn.execute('select 1 from public.company_members where company_id=%s and user_id=%s',(company_id,user_id)).fetchone():
            raise HTTPException(404,'Workspace not found')
        rows=conn.execute('select user_id,role,created_at from public.company_members where company_id=%s order by created_at',(company_id,)).fetchall()
    return {'items':rows}

@router.post('/workspaces/{company_id}/members', status_code=201)
def add_member(company_id: str, payload: InviteMember, user_id: str = Depends(current_user)):
    with user_connection(user_id) as conn:
        actor=conn.execute('select role from public.company_members where company_id=%s and user_id=%s',(company_id,user_id)).fetchone()
        if not actor: raise HTTPException(404,'Workspace not found')
        if actor['role'] not in ('owner','admin'): raise HTTPException(403,'Only workspace owners and admins can add members')
        row=conn.execute("insert into public.company_members(company_id,user_id,role) values(%s,%s,%s) on conflict(company_id,user_id) do update set role=excluded.role returning user_id,role,created_at",(company_id,payload.user_id,payload.role)).fetchone()
    return row
