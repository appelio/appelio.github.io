const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
const code=fs.readFileSync(require("node:path").join(__dirname,"../search.js"),"utf8").split("const motionMedia=")[0];
const context=vm.createContext({navigator:{language:"ja-JP"},console});
vm.runInContext(code,context);
(async()=>{
 await vm.runInContext(`(async()=>{
  const a={repo:"Example/App",name:"CAD",description:"Diseño mecánico",excerpt:"",topics:[]};
  const c={apps:[a],index:{}};
  acceptTranslations({schema:1,apps:{"example/app":{description:{original:a.description,source:"es",ja:"機械設計のツール",en:"Mechanical design tool"}}}});
  if(fieldText(a,"description").value!=="機械設計のツール")throw Error("Japanese");
  translationLanguage="en";
  if(fieldText(a,"description").value!=="Mechanical design tool")throw Error("English");
  translationLanguage="original";
  if(fieldText(a,"description").value!==a.description)throw Error("Original");
  if((await ranked(c,"機械設計")).length!==1)throw Error("Japanese translated search");
  if((await ranked(c,"mechanical tool")).length!==1)throw Error("English token search");
  if((await ranked(c,"CAD")).length!==1)throw Error("Original name search");
  a.description="Updated description";
  if(fieldText(a,"description","ja").translated)throw Error("Stale translation");
  if((await ranked(c,"機械設計")).length)throw Error("Stale translation search");
  if(acceptTranslations({schema:0,apps:{}}))throw Error("Invalid cache accepted");
 })()`,context);
 console.log("Translation display, source fallback and multilingual search passed");
})().catch(e=>{console.error(e);process.exit(1)});
