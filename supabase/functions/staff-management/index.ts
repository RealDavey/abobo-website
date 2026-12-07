// Preview staff administration. The service key stays inside the Edge runtime.
const base = Deno.env.get('SUPABASE_URL')!;
const service = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
const allowedOrigin = 'https://8001-i0o0uu6e47t7f0pzwmgqu.e2b.app';
const cors = {'Access-Control-Allow-Origin': allowedOrigin, 'Access-Control-Allow-Headers': 'authorization, apikey, content-type, x-client-info', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Vary': 'Origin', 'Cache-Control': 'no-store'};
const response = (status:number, obj:unknown) => new Response(JSON.stringify(obj), {status, headers:{...cors,'Content-Type':'application/json'}});
const svcHeaders = {'apikey':service,'Authorization':'Bearer '+service,'Content-Type':'application/json'};
async function rpc(name:string, args:Record<string,unknown> = {}) {
  const r = await fetch(base+'/rest/v1/rpc/'+name, {method:'POST',headers:svcHeaders,body:JSON.stringify(args)});
  if (!r.ok) throw new Error('Service request failed');
  const t=await r.text(); return t?JSON.parse(t):null;
}
Deno.serve(async req => {
 if(req.headers.get('origin') && req.headers.get('origin')!==allowedOrigin) return response(403,{error:'Origin not allowed.'});
 if(req.method==='OPTIONS') return new Response(null,{status:204,headers:cors});
 if(req.method!=='POST') return response(405,{error:'Method not allowed.'});
 const token=req.headers.get('Authorization') || '';
 if(!/^Bearer [A-Za-z0-9._-]+$/.test(token)) return response(401,{error:'Sign in first.'});
 try {
  // Validate both the bearer token and its explicit admin role for every action.
  const headers={'apikey':service,'Authorization':token,'Content-Type':'application/json'};
  const userResponse=await fetch(base+'/auth/v1/user',{headers});
  if(!userResponse.ok) return response(401,{error:'Session expired. Sign in again.'});
  const user=await userResponse.json();
  const check=await fetch(base+'/rest/v1/rpc/abobo_admin_is_authorized',{method:'POST',headers,body:'{}'});
  if(!check.ok || await check.json()!==true) return response(403,{error:'Administrator access required.'});
  if((Number(req.headers.get('content-length'))||0)>8192) return response(413,{error:'Request too large.'});
  const raw=await req.text(); if(raw.length>8192)return response(413,{error:'Request too large.'});
  let data; try{data=JSON.parse(raw)}catch{return response(400,{error:'Invalid request.'})}
  if(!data || typeof data!=='object')return response(400,{error:'Invalid request.'});
  if(data.action==='list') return response(200,{staff:await rpc('abobo_managed_staff_list')});
  if(data.action==='create'){
   const username=typeof data.username==='string'?data.username.trim().toLowerCase():'';
   const password=data.password;
   if(!/^[a-z0-9][a-z0-9._-]{2,39}$/.test(username) || typeof password!=='string' || !/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,128}$/.test(password)) return response(400,{error:'Use a valid username. Password must be at least 8 characters with a letter, number, upper & lower case, and a special character.'});
   const created=await fetch(base+'/auth/v1/admin/users',{method:'POST',headers:svcHeaders,body:JSON.stringify({email:username+'@staff.abobo.invalid',password,email_confirm:true,user_metadata:{app:'abobo_managed_staff'}})});
   if(!created.ok) return response(created.status===422?409:502,{error:created.status===422?'That username is unavailable. Choose another.':'Could not create staff account.'});
   const account=await created.json();
   try {await rpc('abobo_managed_staff_register',{p_user_id:account.id,p_username:username,p_actor:user.id});}
   catch { // Never grant access to an existing or self-registered account.
    await fetch(base+'/auth/v1/admin/users/'+encodeURIComponent(account.id),{method:'DELETE',headers:svcHeaders});
    return response(500,{error:'Account could not be authorised; contact the project owner.'});
   }
   return response(201,{ok:true,username});
  }
  if(data.action==='reset_password'){
   if(typeof data.user_id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(data.user_id)||typeof data.password!=='string'||!/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,128}$/.test(data.password)) return response(400,{error:'Use a valid staff account. Password must be at least 8 characters with a letter, number, upper & lower case, and a special character.'});
   const permitted=await rpc('abobo_managed_staff_reset_allowed',{p_user_id:data.user_id,p_actor:user.id});
   if(permitted!==true) return response(403,{error:'This staff account cannot be reset here.'});
   const updated=await fetch(base+'/auth/v1/admin/users/'+encodeURIComponent(data.user_id),{method:'PUT',headers:svcHeaders,body:JSON.stringify({password:data.password})});
   if(!updated.ok)return response(502,{error:'Could not reset this password. Please try again.'});
   try {await rpc('abobo_managed_staff_reset_audit',{p_user_id:data.user_id,p_actor:user.id});}
   catch {return response(200,{ok:true,warning:'Password changed, but the audit record could not be saved. Contact the project owner.'});}
   return response(200,{ok:true});
  }
  if(data.action==='access'){
   if(typeof data.user_id!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(data.user_id)||typeof data.active!=='boolean') return response(400,{error:'Invalid staff account.'});
   await rpc('abobo_managed_staff_access',{p_user_id:data.user_id,p_active:data.active,p_actor:user.id});
   return response(200,{ok:true});
  }
  return response(400,{error:'Invalid action.'});
 } catch {return response(500,{error:'Staff management is temporarily unavailable.'});}
});
