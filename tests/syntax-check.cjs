const fs = require('fs');
const files = ['auth-client.js', 'portal.html', 'curriculum.html', 'admin.html', 'staff.html', 'reset.html', 'upload.html'];
let allOk = true;
for (const f of files) {
  let code = fs.readFileSync(f, 'utf8');
  if (f.endsWith('.html')) {
    const m = code.match(/<script>([\s\S]*?)<\/script>\s*<\/body>/);
    code = m ? m[1] : code;
  }
  try { new Function(code); console.log(f + ': OK'); }
  catch (e) { console.log(f + ': ERROR - ' + e.message); allOk = false; }
}
if (allOk) console.log('\nAll JS syntax checks passed.');
process.exitCode = allOk ? 0 : 1;
