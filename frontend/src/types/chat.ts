export type ChatResponse={session_id:string;answer:string;intent:string;status:string;proof:Record<string,unknown>[];structured?:StructuredResult};
export type Message={role:'user'|'assistant';text:string;response?:ChatResponse};
export type StructuredResult={response_type:'table'|'number';title:string;total_count:number;columns:{key:string;label:string}[];rows:Record<string,unknown>[];page:number;page_size:number;filters:Record<string,unknown>;sort?:string;descending:boolean;search:string};
