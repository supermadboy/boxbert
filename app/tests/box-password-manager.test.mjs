import test from 'node:test';
import assert from 'node:assert/strict';
import {boxPasswordManager} from '../src/box-password-manager.mjs';

function mock(entry){
 const calls=[];
 const scope={isSecureContext:true,PasswordCredential:class {constructor(fields){Object.assign(this,fields,{type:'password'});}},
  navigator:{credentials:{async get(options){calls.push(options);return entry;},async store(credential){calls.push(credential);}}}};
 return {scope,calls};
}

test('requires a secure context and a supporting browser',()=>{
 const {scope}=mock(null);
 assert.equal(boxPasswordManager({...scope,isSecureContext:false}),null);
 assert.equal(boxPasswordManager({...scope,navigator:{}}),null);
 assert.equal(boxPasswordManager({...scope,PasswordCredential:undefined}),null);
});
test('only loads an explicitly selected credential for boxbert',async()=>{
 const {scope,calls}=mock({type:'password',id:'boxbert',password:'test-only'});
 const manager=boxPasswordManager(scope);
 assert.equal(calls.length,0);
 assert.equal(await manager.load(),'test-only');
 assert.deepEqual(calls,[{password:true,mediation:'required'}]);
 for(const entry of [null,{type:'password',id:'someone-else',password:'other'},{type:'public-key',id:'boxbert'},{type:'password',id:'boxbert',password:''}]){
  assert.equal(await boxPasswordManager(mock(entry).scope).load(),null);
 }
});
test('explicit save delegates to browser and never calls Web Storage',async()=>{
 const {scope,calls}=mock(null);
 for(const name of ['localStorage','sessionStorage','indexedDB'])Object.defineProperty(scope,name,{get(){throw new Error('unexpected persistence');}});
 const manager=boxPasswordManager(scope);
 await assert.rejects(manager.save(''),TypeError);
 assert.equal(calls.length,0);
 await manager.save('test-only');
 assert.deepEqual({...calls[0]},{type:'password',id:'boxbert',name:'Boxbert',password:'test-only'});
});
