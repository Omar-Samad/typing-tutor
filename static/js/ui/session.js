import {createEngine} from "../core/index.js";

export const seed=()=>crypto.getRandomValues(new Uint32Array(1))[0];

export function openSession(config){
  return createEngine({...config,result_id:crypto.randomUUID()});
}
