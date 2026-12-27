const assert=require("node:assert/strict");
const vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.attrs={};}
 append(...items){this.children.push(...items)}
 replaceChildren(...items){this.children=items}
 setAttribute(key,value){this.attrs[key]=value}
}
const cards=new Element("section");
const ctx=vm.createContext({navigator:{language:"ja-JP"},document:{createElement:tag=>new Element(tag),getElementById:()=>cards},URL,console});
const code=fs.readFileSync(path.join(__dirname,"../search.js"),"utf8");
vm.runInContext(code.split("const motionMedia=")[0]+"\nfunction canAnimate(){return false}\n"+code.slice(code.indexOf("function addCard("),code.indexOf("function renderMore(")),ctx);
vm.runInContext(`
const app={repo:"example/app",name:"Example",url:"https://example.github.io/app/",description:"App description",excerpt:"README excerpt",topics:["test"]};
acceptTranslations({schema:1,apps:{"example/app":{description:{original:app.description,source:"en",ja:"アプリの説明"}}}});
addCard(app);
addCard({...app,url:"javascript:alert(1)"});
`,ctx);
assert.equal(cards.children.length,1);
const [icon,body]=cards.children[0].children;
const [main,translation,tags,links,readme]=body.children;
const url="https://example.github.io/app/";
assert.equal(icon.tag,"a");assert.equal(icon.href,url);assert.equal(icon.attrs["aria-label"],"Exampleを開く");
assert.equal(main.tag,"a");assert.equal(main.href,url);assert.equal(main.children[0].tag,"h3");
assert.equal(main.children[2].textContent,"英語");
assert.equal(main.children[3].textContent,"アプリの説明");
assert.equal(translation.tag,"details");assert.equal(translation.children[0].tag,"summary");
assert.equal(links.children.length,1);assert.equal(links.children[0].href,"https://github.com/example/app");
assert.equal(readme.children[1].tag,"a");assert.equal(readme.children[1].href,url);
for(const a of [icon,main,links.children[0],readme.children[1]]){assert.equal(a.target,"_blank");assert.equal(a.rel,"noopener noreferrer")}
console.log("Direct app links, translation disclosure and separate source link passed");
vm.runInContext(`
const external={repo:"external/demo",registered:true,reviewed:true,name:"External",url:"https://example.org/app/",homepage:"https://example.org/",manual:"https://example.org/manual/",description:"Descrição"};
acceptTranslations({schema:1,apps:{"external/demo":{description:{original:external.description,source:"pt",ja:"説明"}}}});
addCard(external);
addCard({...external,reviewed:false});
`,ctx);
assert.equal(cards.children.length,2);
const [,externalBody]=cards.children[1].children;
assert.equal(externalBody.children[0].href,"https://example.org/app/");
assert.equal(externalBody.children[0].children[2].textContent,"ポルトガル語");
assert.equal(externalBody.children[0].children[3].textContent,"説明");
assert.doesNotMatch(externalBody.children[1].children[0].textContent,/説明原文/);
const extraLinks=externalBody.children[3].children;
assert.deepEqual(extraLinks.map(a=>a.href),["https://example.org/","https://example.org/manual/"]);
console.log("Approved external direct link, homepage, manual and source language passed");
