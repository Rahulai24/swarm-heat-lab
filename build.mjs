import {mkdir,copyFile,readFile,writeFile,readdir} from 'node:fs/promises';
import {join} from 'node:path';
import {zipSync} from 'fflate';
await mkdir('dist/vendor',{recursive:true});
for (const name of ['three.module.js','three.core.js']) await copyFile('node_modules/three/build/'+name,'dist/vendor/'+name);
const controls=await readFile('node_modules/three/examples/jsm/controls/OrbitControls.js','utf8');
await writeFile('dist/vendor/OrbitControls.js',controls.replace("from 'three'","from './three.module.js'"));
await copyFile('node_modules/three/LICENSE','dist/vendor/THREE-LICENSE.txt');
const entries={};
async function collect(dir){for(const entry of await readdir(dir,{withFileTypes:true})){const path=join(dir,entry.name);if(entry.isDirectory())await collect(path);else entries[path.slice(6)]=new Uint8Array(await readFile(path));}}
await collect('study');
await mkdir('dist/assets',{recursive:true});
await writeFile('dist/assets/simulation.zip',zipSync(entries,{level:6}));
console.log('Built the 3D lab and downloadable simulation study.');
