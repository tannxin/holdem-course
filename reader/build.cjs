const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { marked } = require("marked");
const align = require("./equations.cjs");
process.chdir(path.join(__dirname, ".."));
const read = p => fs.readFileSync(p, "utf8");
const groups = require("./parts.json");
const files = [...Array.from({length:22}, (_,i) => "chapters/" + String(i).padStart(2,"0") + ".md"),
    ...["glossary","formulas","review","reading"].map(n => "appendices/"+n+".md")];
const md = files.map(p => read(p).split("<!-- navigation -->")[0].trim());
const ids = files.map(p => path.basename(p,".md"));
const titles = md.map(s => s.split("\n")[0].replace(/^# /,""));
let total = 0, terms = 0, group = "", nav = "", body = "";
for (const p of [...files,"README.md","reader/README.md","PLAN.md"]) {
    for (const [,link] of read(p).matchAll(/\]\(([^)\n]+)\)/g)) {
        if (/^https?:/.test(link) || link === "../docs/index.html") continue;
        assert(fs.existsSync(path.resolve(path.dirname(p), link.split("#")[0])), p+" ➜ "+link);
    }
}
function format(text) {
    return align(marked.parse(text)).replaceAll(/href="\.\.\/chapters\/(\d+)\.md"/g,'href="#$1"')
      .replaceAll("<table>",'<div class="table"><table>').replaceAll("</table>","</table></div>")
      .replace(/(<pre>[\s\S]*?<\/pre>|<[^>]+>)|([AKQJT2-9])([♠♥♦♣])/g, (m,html,r,s) =>
         html || '<span class="card">'+r+s+'</span>');
}
function exerciseParts(s) {
    return s.trim().split(/\n(?=\*\*\d+\.)/).map((x,i)=>{
        assert(x.startsWith("**"+(i+1)+"."), "缺题或题号错误 "+x.slice(0,28));
        return x;
    });
}
for (const [i, full] of md.entries()) {
    const id=ids[i], title=titles[i], [prefix, ...name] = title.split("　");
    const isChapter = i >= 1 && i <= 21;
    if (isChapter) assert.equal(prefix, "第 "+i+" 章");
    if (groups[id]) { group=groups[id]; nav+='<h3>'+group+'</h3>'; }
    const marker = isChapter ? id : id==="00" ? prefix : prefix.slice(-1);
    nav += '<a href="#'+id+'"><b>'+marker+'</b>'+name.join("　")+'</a>';
    const [content, exercises] = full.slice(full.indexOf("\n")).split("\n## 练习\n");
    let html=format(content);
    if (id==="00") {
        const headings = [...content.matchAll(/^## (.+)$/gm)].map(m=>m[1]);
        assert.deepEqual([...content.matchAll(/\]\(#(.+?)\)/g)].map(m=>m[1]), headings.slice(1), "开卷分类目录与标题不符");
        // Keep the GitHub heading links in Markdown, use short anchors in the one-file reader.
        html=html.replace(/<h2>([^<]+)<\/h2>/g, (_,name)=>'<h2 id="00-'+headings.indexOf(name)+'">'+name+'</h2>')
          .replace(/href="#([^"]+)"/g,(m,target)=>{
            const pos=headings.indexOf(decodeURIComponent(target));
            return pos<0 ? m : 'href="#00-'+pos+'"';
          });
        html=html.replace(/<ul>([\s\S]*?)<\/ul>/,(_,list)=>{
            const topics=list.match(/<a href="#00-\d+">[^<]+<\/a>/g);
            assert.equal(topics.length,headings.length-2);
            return '<ul class="topics">'+topics.map(link=>'<li>'+link+'</li>').join("")+'</ul>';
        });
        const names=new Set();
        for (const [,row] of html.matchAll(/<tbody>([\s\S]*?)<\/tbody>/g)) {
            for (const [,cells] of row.matchAll(/<tr>([\s\S]*?)<\/tr>/g)) {
                const fields=[...cells.matchAll(/<td>(.*?)<\/td>/g)].map(m=>m[1]);
                assert.equal(fields.length,3,cells);
                assert(fields[0] && fields[1] && fields[2].includes('href="#'),cells);
                assert(!names.has(fields[0]),"重复词条 "+fields[0]);
                names.add(fields[0]);
            }
        }
        terms=names.size;
        assert(terms>=300,"开卷词条不全");
    }
    if(isChapter) {
        assert(exercises?.includes("\n## 题解\n"),id);
        const [q,a] = exercises.split("\n## 题解\n");
        const start = q.indexOf("**1.");
        assert(start>=0,id);
        const questions=exerciseParts(q.slice(start)), answers=exerciseParts(a);
        assert.equal(questions.length,answers.length,id);
        html += '<h2 class="questions">练习</h2>'+format(q.slice(0,start));
        for (const [j,question] of questions.entries()) {
            const answer=answers[j].replace(/^\*\*\d+\.\*\*\s*/,"");
            html += '<section class="task">'+format(question)+'<details><summary>第 '+(j+1)+' 题详解</summary>'+format(answer)+'</details></section>';
            total++;
        }
    }
    let links = '<footer>';
    if(i) links+='<a href="#'+ids[i-1]+'">← '+titles[i-1]+'</a>';
    else links+='<a href="#home">← 书封</a>';
    if(i+1<ids.length) links+='<a href="#'+ids[i+1]+'">'+titles[i+1]+' →</a>';
    else links+='<a href="#home">回到书封 ↑</a>';
    body += '<article data-page="'+id+'" hidden><div class="eyebrow">'+(group?group+'　 /　':'')+prefix+'</div><h1>'+name.join("　")+'</h1>'+html+links+'</footer></article>\n';
}
assert.equal(total,100);
const out = read('reader/frame.html').replace('/*STYLE*/', () => read('reader/style.css') + '\n' + read('reader/equations.css'))
   .replace('<!--INDEX-->',()=>nav).replace('<!--BOOK-->',()=>body)
   .replace('/*SCRIPT*/',()=>read('reader/app.js'));
assert(!out.includes('href="../'),"阅读版仍有相对链接");
if (process.argv.includes('--check')) assert(out===read('docs/index.html'),"请先运行 npm run build");
else fs.writeFileSync("docs/index.html",out);
console.log('开卷 '+terms+' 条术语、21 章、'+total+' 道题、4 份附录，'+md.join("").match(/[一-鿿]/g).length+' 个汉字。');
