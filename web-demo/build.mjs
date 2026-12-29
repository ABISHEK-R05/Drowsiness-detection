import { mkdir, copyFile, readFile, rm } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
const models = {
  'haarcascade_frontalface_default.xml': '0f7d4527844eb514d4a4948e822da90fbb16a34a0bbbbc6adc6498747a5aafb0',
  'haarcascade_eye_tree_eyeglasses.xml': 'e32f9c67935c33e9d1331eb14fa58554ff17835c03742663bcb97a892e936a57'
};
await rm('dist', {recursive:true, force:true});
await mkdir('dist/models', {recursive:true});
await mkdir('public/models', {recursive:true});
for (const [name, sha] of Object.entries(models)) {
  const cache = `public/models/${name}`;
  try { await readFile(cache); } catch {
    execFileSync('curl', ['--fail','--location','--retry','2','--max-time','60',`https://raw.githubusercontent.com/opencv/opencv/4.10.0/data/haarcascades/${name}`,'-o',cache], {stdio:'inherit'});
  }
  if (createHash('sha256').update(await readFile(cache)).digest('hex') !== sha) throw new Error(`Classifier checksum mismatch: ${name}`);
  await copyFile(cache, `dist/models/${name}`);
}
for (const name of ['index.html','styles.css','app.js','detection.js']) await copyFile(name,`dist/${name}`);
await copyFile('node_modules/@techstark/opencv-js/dist/opencv.js','dist/opencv.js');
await copyFile('node_modules/@techstark/opencv-js/LICENSE','dist/opencv-LICENSE.txt');
console.log('Ready: dist/');
