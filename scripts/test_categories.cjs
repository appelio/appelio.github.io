const assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
const c=vm.createContext({navigator:{language:"ja-JP"},URL,console});
vm.runInContext(fs.readFileSync(path.join(__dirname,"../search.js"),"utf8").split("const motionMedia=")[0],c);
(async()=>{
 const result=await vm.runInContext(`ranked({apps:[
  {name:"SolidCraft",description:"3D CAD",topics:["engineering"],known:true},
  {name:"A-CAD",description:"CAD 2D paramétrico",topics:["cad","education"]},
  {name:"Arcade",description:"Browser game",topics:["javascript","game"]},
  {name:"Circuit lab",description:"Electronic circuit simulator",topics:["electronics"]},
 ],index:{}},"技術")`,c);
 assert.deepEqual(Array.from(result,x=>x.i),[0,1,3]);
 assert.equal(vm.runInContext('categoryMatches({name:"Puzzle",description:"game",topics:[]},"ゲーム")',c),true);
 assert.equal(vm.runInContext('appURL({repo:"external/example",url:"https://example.org/app/",registered:true,reviewed:true})',c),"https://example.org/app/");
 for(const url of ["http://example.org","https://localhost","https://192.168.0.1","https://user@example.org","https://example.org:8080","javascript:alert(1)"]){
  c.url=url;assert.equal(vm.runInContext('appURL({repo:"external/example",url,registered:true,reviewed:true})',c),null);
 }
 assert.equal(vm.runInContext('appURL({repo:"a/b",url:"https://example.org/app/"})',c),null);
 console.log("Category classification and external URL policy passed");
})().catch(e=>{console.error(e);process.exit(1)});
