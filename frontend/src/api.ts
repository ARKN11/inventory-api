const BASE=(import.meta.env.VITE_API_BASE_URL||"http://127.0.0.1:8000/api/v1").replace(/\/$/,"");
const AK="inventory_access_token",RK="inventory_refresh_token";
export type Tokens={access_token:string;refresh_token:string;token_type:"bearer"};
export type Product={id:number;name:string;price:number;stock:number;category:string};
export type Category={id:number;name:string};
export type User={id:number;email:string;is_active:boolean;role_id:number};
export type Permission={id:number;name:string;description:string};
export type Role={id:number;name:string;description:string|null;permissions:Permission[]};
let access=sessionStorage.getItem(AK);
export function saveTokens(t:Tokens){access=t.access_token;sessionStorage.setItem(AK,t.access_token);sessionStorage.setItem(RK,t.refresh_token)}
export function clearTokens(){access=null;sessionStorage.removeItem(AK);sessionStorage.removeItem(RK)}
export function hasSession(){return Boolean(access&&sessionStorage.getItem(RK))}
async function refresh(){const token=sessionStorage.getItem(RK);if(!token)return false;try{const r=await fetch(BASE+"/auth/refresh",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh_token:token})});if(!r.ok)return false;saveTokens(await r.json() as Tokens);return true}catch{return false}}
async function req<T>(path:string,init:RequestInit={}):Promise<T>{const headers=new Headers(init.headers);if(init.body&&!headers.has("Content-Type"))headers.set("Content-Type","application/json");if(access)headers.set("Authorization","Bearer "+access);let r:Response;try{r=await fetch(BASE+path,{...init,headers})}catch{throw new Error("ارتباط با سرور برقرار نشد؛ آدرس API و روشن بودن بک‌اند را بررسی کنید.")}if(r.status===401&&path!=="/auth/login"&&path!=="/auth/refresh"){if(await refresh())return req<T>(path,init);clearTokens();window.dispatchEvent(new Event("auth:expired"))}if(r.status===204)return undefined as T;const data=await r.json().catch(()=>null);if(!r.ok)throw new Error(typeof data?.detail==="string"?data.detail:r.status===403?"برای این عملیات مجوز کافی ندارید.":"درخواست با خطا مواجه شد.");return data as T}
const body=(method:string,data?:unknown):RequestInit=>({method,...(data===undefined?{}:{body:JSON.stringify(data)})});
export const api={
 login:(email:string,password:string)=>req<Tokens>("/auth/login",body("POST",{email,password})),
 logout:async()=>{const t=sessionStorage.getItem(RK);if(t)await req<void>("/auth/logout",body("POST",{refresh_token:t}));clearTokens()},
 products:()=>req<Product[]>("/products?skip=0&limit=100"),
 createProduct:(d:Omit<Product,"id">)=>req<Product>("/products",body("POST",d)),
 updateProduct:(id:number,d:Partial<Omit<Product,"id">>)=>req<Product>("/products/"+id,body("PATCH",d)),
 deleteProduct:(id:number)=>req<void>("/products/"+id,{method:"DELETE"}),
 categories:()=>req<Category[]>("/categories"),
 createCategory:(name:string)=>req<Category>("/categories",body("POST",{name})),
 updateCategory:(id:number,name:string)=>req<Category>("/categories/"+id,body("PUT",{name})),
 deleteCategory:(id:number)=>req<void>("/categories/"+id,{method:"DELETE"}),
 users:()=>req<User[]>("/users"),
 createUser:(data:{email:string;password:string;role_id:number})=>req<User>("/users",body("POST",data)),
 updateUser:(id:number,data:{is_active?:boolean;role_id?:number})=>req<User>("/users/"+id,body("PATCH",data)),
 roles:()=>req<Role[]>("/roles"),
 createRole:(data:{name:string;description?:string})=>req<Role>("/roles",body("POST",data)),
 updateRole:(id:number,data:{name?:string;description?:string|null})=>req<Role>("/roles/"+id,body("PATCH",data)),
 deleteRole:(id:number)=>req<void>("/roles/"+id,{method:"DELETE"}),
 permissions:()=>req<Permission[]>("/permissions"),
 assignPermissions:(id:number,permission_ids:number[])=>req<Role>("/roles/"+id+"/permissions",body("PUT",{permission_ids}))
};
