/** Hashed data assets cache independently from application code. Never substitute analytics. */
export async function loadAsset<T>(url:string):Promise<T>{
 const response=await fetch(url,{headers:{Accept:'application/json'}});
 if(!response.ok)throw new Error('Saved market data could not be loaded. Reload to try again.');
 return response.json() as Promise<T>;
}
