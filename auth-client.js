/* Supabase browser client: publishable project key only; no service key or Gemini key. */
(function(){'use strict';
 const BASE='https://mhrbgoriltfglfatudey.supabase.co';
 const KEY='sb_publishable_ktiw6Ul7DoA-zl2FQUvh9A_SORSNp2-';
 const SLOT='abobo_auth_session_v1';let refreshing=null;
 function get(){try{return JSON.parse(sessionStorage.getItem(SLOT)||'null')}catch(e){return null}}
 function save(data){if(!data||!data.access_token||!data.refresh_token)throw Error('No session was returned.');const s={access_token:data.access_token,refresh_token:data.refresh_token,expires_at:Math.floor(Date.now()/1000)+(data.expires_in||3600)};sessionStorage.setItem(SLOT,JSON.stringify(s));return s}
 async function call(path,opts){opts=opts||{};let headers={'apikey':KEY,'Content-Type':'application/json',...(opts.headers||{})};let res;try{res=await fetch(BASE+path,{...opts,headers:headers,cache:'no-store'})}catch(e){throw Error('Could not connect to the account service. Check your internet connection.')};let raw=await res.text(),data;try{data=raw?JSON.parse(raw):null}catch(e){throw Error('The account service returned an unexpected response. Please try again from the running website preview.')}if(!res.ok){let msg=data?.msg||data?.error_description||data?.message||data?.error||'The request could not be completed.';throw Error(typeof msg==='string'?msg:'The request could not be completed.')}return data}
 async function access(){let s=get();if(!s)throw Error('Please sign in.');if(s.expires_at>Date.now()/1000+45)return s.access_token;if(!refreshing)refreshing=call('/auth/v1/token?grant_type=refresh_token',{method:'POST',body:JSON.stringify({refresh_token:s.refresh_token})}).then(save).catch(function(e){sessionStorage.removeItem(SLOT);throw e}).finally(function(){refreshing=null});return (await refreshing).access_token}
 async function signed(path,opts){let token=await access();opts=opts||{};return call(path,{...opts,headers:{...(opts.headers||{}),Authorization:'Bearer '+token}})}
 async function signup(email,password,name,matric){let redirect=location.origin+'/portal.html';return call('/auth/v1/signup?redirect_to='+encodeURIComponent(redirect),{method:'POST',body:JSON.stringify({email,password,data:{app:'abobo_student_portal',full_name:name,matric_number:matric}})})}
 async function login(email,password){let d=await call('/auth/v1/token?grant_type=password',{method:'POST',body:JSON.stringify({email,password})});save(d);return d.user}
 async function changePassword(password){return signed('/auth/v1/user',{method:'PUT',body:JSON.stringify({password})})}
 async function logout(){try{await signed('/auth/v1/logout',{method:'POST'})}catch(e){}finally{sessionStorage.removeItem(SLOT)}}
 async function profile(){let user=await signed('/auth/v1/user');let rows=await signed('/rest/v1/abobo_student_profiles?select=user_id,full_name,matric_number,approval_status&user_id=eq.'+encodeURIComponent(user.id));return rows[0]||null}
 async function isStaff(){return signed('/rest/v1/rpc/abobo_staff_is_authorized',{method:'POST',body:'{}'})}
 async function hasAdminRole(){return signed('/rest/v1/rpc/abobo_admin_has_role',{method:'POST',body:'{}'})}
 async function isAdmin(){return signed('/rest/v1/rpc/abobo_admin_is_authorized',{method:'POST',body:'{}'})}
 async function hasStaffRole(){return signed('/rest/v1/rpc/abobo_staff_has_role',{method:'POST',body:'{}'})}
 async function currentUser(){return signed('/auth/v1/user')}
 async function enrollTotp(){return signed('/auth/v1/factors',{method:'POST',body:JSON.stringify({factor_type:'totp'})})}
 async function verifyTotp(id,code){let path='/auth/v1/factors/'+encodeURIComponent(id);let challenge=await signed(path+'/challenge',{method:'POST',body:'{}'});let result=await signed(path+'/verify',{method:'POST',body:JSON.stringify({challenge_id:challenge.id,code})});save(result);return result.user}
 async function pending(){return signed('/rest/v1/rpc/abobo_pending_students',{method:'POST',body:'{}'})}
 async function review(student_id,decision){return signed('/rest/v1/rpc/abobo_review_student',{method:'POST',body:JSON.stringify({student_id,decision})})}
 async function rosterList(search){return signed('/rest/v1/rpc/abobo_roster_list',{method:'POST',body:JSON.stringify({p_search:search||'',p_limit:500})})}
 async function rosterImport(rows,fileName){return signed('/rest/v1/rpc/abobo_roster_import',{method:'POST',body:JSON.stringify({p_rows:rows,p_file_name:fileName||''})})}
 async function rosterUpdate(id,fullName,matricNumber,programme){return signed('/rest/v1/rpc/abobo_roster_update',{method:'POST',body:JSON.stringify({p_id:id,p_full_name:fullName,p_matric_number:matricNumber,p_programme:programme})})}
 async function rosterDelete(id){return signed('/rest/v1/rpc/abobo_roster_delete',{method:'POST',body:JSON.stringify({p_id:id})})}
 async function serverEvents(limit){return signed('/rest/v1/rpc/abobo_server_events',{method:'POST',body:JSON.stringify({p_limit:limit||100})})}
 async function activityLog(limit){return signed('/rest/v1/rpc/abobo_admin_activity_log',{method:'POST',body:JSON.stringify({p_limit:limit||100})})}
 async function recover(email,redirect){return call('/auth/v1/recover?redirect_to='+encodeURIComponent(redirect),{method:'POST',body:JSON.stringify({email})})}
 /* --- Admin email-OTP MFA (built-in mailer, no SMTP required) --- */
 async function adminLoginInfo(username){var rows=await call('/rest/v1/rpc/abobo_admin_login_info',{method:'POST',body:JSON.stringify({p_username:username})});return Array.isArray(rows)&&rows.length?rows[0]:null}
 async function requestMfaCode(email){return call('/auth/v1/otp',{method:'POST',body:JSON.stringify({email})})}
 async function verifyMfaCode(email,code){var d=await call('/auth/v1/verify',{method:'POST',body:JSON.stringify({type:'email',email,token:code})});if(d&&d.access_token&&d.refresh_token)save(d);return d}
 async function mfaStatus(){var rows=await signed('/rest/v1/rpc/abobo_admin_mfa_status',{method:'POST',body:'{}'});if(!Array.isArray(rows)||!rows.length)return{enabled:false,enrolled_at:null};return rows[0]}
 async function enrollMfa(){return signed('/rest/v1/rpc/abobo_admin_mfa_enroll',{method:'POST',body:'{}'})}
 async function disableMfa(){return signed('/rest/v1/rpc/abobo_admin_mfa_disable',{method:'POST',body:'{}'})}
 async function completeMfa(){return signed('/rest/v1/rpc/abobo_admin_mfa_complete',{method:'POST',body:'{}'})}
 /* --- CBT (Computer-Based Test) AI question generation --- */
 async function cbtGenerate(message,course,history){return signed('/functions/v1/cbt-generate',{method:'POST',body:JSON.stringify({message,course,history})})}
 async function curriculumList(){var rows=await signed('/rest/v1/rpc/abobo_curriculum_list',{method:'POST',body:JSON.stringify({p_limit:200})});return Array.isArray(rows)?rows:[]}
 async function curriculumSave(course,content){return signed('/rest/v1/rpc/abobo_curriculum_save',{method:'POST',body:JSON.stringify({p_course:course,p_content:content})})}
 async function curriculumDelete(id){return signed('/rest/v1/rpc/abobo_curriculum_delete',{method:'POST',body:JSON.stringify({p_id:id})})}
 window.AboboAuth={get,access,signup,login,logout,changePassword,profile,isStaff,hasStaffRole,hasAdminRole,isAdmin,currentUser,enrollTotp,verifyTotp,pending,review,rosterList,rosterImport,rosterUpdate,rosterDelete,activityLog,serverEvents,recover,signed,adminLoginInfo,requestMfaCode,verifyMfaCode,mfaStatus,enrollMfa,disableMfa,completeMfa,cbtGenerate,curriculumList,curriculumSave,curriculumDelete};
})();
