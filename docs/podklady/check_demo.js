// Porovnání ukázky z docs/index.html se známými výsledky sim/pexeso_sim.py
const S=require('./index_script.js');
const cases=[
 ['N=64 5v4',64,5,4,false,'76.8-77.0 % výher'],
 ['N=36 5v4',36,5,4,false,'68.1'],
 ['N=16 5v4',16,5,4,false,'58.9'],
 ['N=64 6v4',64,6,4,false,'93.0'],
 ['N=64 3v2',64,3,2,false,'92.1-92.3'],
 ['N=64 4v4',64,4,4,false,'43 / 13.7 remíz, 162 tahů'],
 ['N=64 64v64',64,64,64,false,'51 tahů'],
 ['N=64 lazy8 v 8',64,8,8,true,'68.8'],
 ['N=64 lazy2 v 2',64,2,2,true,'11.7'],
 ['N=64 lazy8 v 9',64,8,9,true,'46.9'],
 ['N=36 lazy8 v 8',36,8,8,true,'<=54.8'],
];
const rnd=S.rng(12345);
for(const c of cases){const a=S.batch(c[1],c[2],c[3],c[4],10000,rnd,S.empty(),0);
 console.log(c[0].padEnd(18),'W',(100*a.w/a.n).toFixed(1),'D',(100*a.d/a.n).toFixed(1),'L',(100*a.l/a.n).toFixed(1),'tahy',(a.t/a.n).toFixed(0),'| Python:',c[5]);}
