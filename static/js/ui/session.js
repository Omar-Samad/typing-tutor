import {createEngine} from "../core/index.js";

export const seed=()=>crypto.getRandomValues(new Uint32Array(1))[0];

// Prefer native expanded settings. Only adapt the two known v1 rejections.
export function openSession(config){
  const options={...config,result_id:crypto.randomUUID()};
  const p=config.practice;
  try{return createEngine(options);}
  catch(err){
    if(!p || !(err instanceof RangeError)) throw err;
    if(p.content_type==="words" && err.message==="Unexpected practice setting"){
      const {mode,amount,numbers,punctuation}=p;
      return createEngine({...options,practice:{mode,amount,numbers,punctuation}});
    }
    if(err.message!=="Practice requires generated text") throw err;
    if(p.mode==="time") throw Error("Preview only. This engine cannot time authored text. Choose Passage or switch to Random words.");
    // v1 exposes finite text through lessons. This local ID never leaves the engine.
    return createEngine({...options,activity:"lesson",lesson_id:1,practice:null});
  }
}

export function submission(engine,config){
  const result=engine.getResult();
  if(!config.practice || !result) return result;
  return {...result,activity:"practice",lesson_id:null,passed:null,practice:config.practice};
}
