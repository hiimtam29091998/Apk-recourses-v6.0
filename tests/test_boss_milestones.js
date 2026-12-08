/** Fast JS/Python parity and integer-boundary smoke test for 2026 boss rewards. */
const assert=require('node:assert/strict');
const cp=require('node:child_process');
const path=require('node:path');
const s=require('../app/src/main/assets/optimizer.js');
const samples=[
 [0,0],[1.199999,0],[1.2,0],[1.207999,0],[1.208,60],[1.999999,5940],[2,6000],[2.029999,6000],[2.03,6060],
 [4.999999,11940],[5,12000],[5.021999,12000],[5.022,12060],
 [6.12,15000],[7.199999,17940],[7.2,18000],
 [7.267999,18000],[7.268,18060],[13.999999,23940],
 [14,24000],[14.104999,24000],[14.105,24060],[24.499999,29940],[24.5,30000]
];
for(const [damage,expected] of samples){
 assert.equal(s.reward(damage),expected,`${damage}G`);
}
const pyCode=`import sys,json;sys.path.insert(0,${JSON.stringify(path.join(__dirname,'../reference'))});from optimizer_dynamic import boss_reward;print(json.dumps([boss_reward(x) for x in json.loads(sys.stdin.read())]))`;
const py=cp.spawnSync('python',['-c',pyCode],{input:JSON.stringify(samples.map(x=>x[0])),encoding:'utf8',timeout:10000});
if(py.status!==0)throw Error(py.stderr);
assert.deepEqual(JSON.parse(py.stdout),samples.map(x=>x[1]));
assert.throws(()=>s.reward(24.500001),/24,5G/);
assert.throws(()=>s.validate({damage_g:24.500001}));
console.log('PASS 20 boss milestones, 6.12G = 15,000, Python/JS parity, unsupported >24.5G');
