import {createContext,useContext,useState,ReactNode} from 'react';import {api,setToken} from '../api/client';
const Auth=createContext({authenticated:false,login:async(_u:string,_p:string)=>{},logout:()=>{}});
export function AuthProvider({children}:{children:ReactNode}){const [authenticated,setAuth]=useState(false);return <Auth.Provider value={{authenticated,login:async(username,password)=>{const r=await api<{access_token:string}>('/auth/login','POST',{username,password});setToken(r.access_token);setAuth(true)},logout:()=>{setToken('');setAuth(false)}}}>{children}</Auth.Provider>}
export const useAuth=()=>useContext(Auth);
