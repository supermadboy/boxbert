const BOX_USER='boxbert';

// Only the browser's own consent UI may persist or retrieve the credential.
// This helper never writes to the app's localStorage or IndexedDB.
export function boxPasswordManager(scope=globalThis){
 const api=scope.navigator?.credentials;
 if(!scope.isSecureContext||typeof scope.PasswordCredential!=='function'||typeof api?.get!=='function'||typeof api?.store!=='function')return null;
 return {
  async load(){
   const entry=await api.get({password:true,mediation:'required'});
   return entry?.type==='password'&&entry.id===BOX_USER&&typeof entry.password==='string'&&entry.password?entry.password:null;
  },
  async save(password){
   if(typeof password!=='string'||!password)throw new TypeError('Kein Box-Passwort');
   await api.store(new scope.PasswordCredential({id:BOX_USER,name:'Boxbert',password}));
  },
 };
}
