#!/usr/bin/env node
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.resolve(__dirname, '..');
const primary = path.join(root, 'frontend', 'public', 'dashboard.html');

console.log('Validating Callbird Studio JavaScript syntax...');
const html = fs.readFileSync(primary, 'utf-8');
const scriptRegex = /<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/gi;

let match;
let count = 0;
while ((match = scriptRegex.exec(html)) !== null) {
  count++;
  try {
    new vm.Script(match[1], { filename: `dashboard_script_${count}.js` });
    console.log(` Script block #${count}: Syntax 100% OK`);
  } catch(e) {
    console.error(` Syntax Error in Script block #${count}:`, e.message);
    process.exit(1);
  }
}

console.log(`All ${count} script block(s) validated successfully!`);
