import {test} from 'node:test';
import assert from 'node:assert/strict';
import {nextDetection, shouldBeep} from './detection.js';
test('20 consecutive eye-missing frames raise alert',()=>{let x={missed:0};for(let i=1;i<=19;i++){x=nextDetection(x.missed,1,0);assert.equal(x.state,'missing')}x=nextDetection(x.missed,1,0);assert.deepEqual(x,{missed:20,state:'alert'})});
test('detected eyes and absent face both reset the counter',()=>{assert.deepEqual(nextDetection(20,1,1),{missed:0,state:'eyes'});assert.deepEqual(nextDetection(20,0,0),{missed:0,state:'no-face'})});
test('alarm cooldown and saturation',()=>{assert.equal(nextDetection(20,1,0).missed,20);assert(!shouldBeep('alert',1500,1000));assert(shouldBeep('alert',2000,1000));assert(!shouldBeep('eyes',2000,1000))});
