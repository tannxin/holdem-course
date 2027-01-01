(() => {
  const one = s=>document.querySelector(s);
  const all = s=>[...document.querySelectorAll(s)];
  const pages = all("article");
  const byId = id => pages.find(el=>el.dataset.page===id);
  const save = (key,value)=>{try{localStorage.setItem("holdem."+key,value)}catch{}};
  const load = key=>{try{return localStorage.getItem("holdem."+key)}catch{return null}};
  const pct=x=>(x*100).toFixed(2)+"%";
  const amount=x=>(x>0?"+":"")+x.toFixed(2);
  function lab(id,title,inputs,compute) {
    const box = one("#calculator").content.firstElementChild.cloneNode(true);
    box.querySelector(".labtitle").textContent=title;
    const fields=[...box.querySelectorAll("input")];
    function refresh(){
      const values=fields.map((el,i)=>{
        el.previousElementSibling.value=el.value+inputs[i][4];
        return Number(el.value);
      });
      box.querySelector(".answer").textContent=compute(...values);
    }
    inputs.forEach(([name,min,max,value,unit,step],i)=>{
      box.querySelectorAll(".left")[i].textContent=name;
      Object.assign(fields[i],{min,max,step:step||1,value});
      fields[i].addEventListener("input",refresh);
    });
    refresh();
    byId(id).querySelector(".questions").before(box);
  }
  lab("05","固定一批补牌，看看能发几张",[["有效补牌数",1,20,9," 张"],["已亮出的对手底牌",0,2,0," 张",2]],(k,n)=>{
    const N=47-n;
    return "翻牌后余 "+N+" 张未知牌。转牌命中 "+pct(k/N)+"，转牌没中后河牌命中 "+pct(k/(N-1))+"。能看两张时，至少中一次的概率为 "+pct(1-(N-k)*(N-k-1)/N/(N-1))+"。";
  });
  lab("06","重算这次跟注 · 原池 60 bb",[["对手下注",1,120,30," bb"],["估计权益",0,100,25,"%"]],(b,e)=>{
    const f=60+2*b;
    return "跟完直接摊牌，底池 "+f+" bb，保本需要 "+pct(b/f)+"。跟注相对弃牌的期望收益为 "+amount(f*e/100-b)+" bb。";
  });
  lab("13","大注能留下几手差牌",[["愿跟 12 的较差组合",0,24,24," 组"],["其中愿跟 20 的比例",0,100,33,"%"]],(n,f)=>{
    const x=(n-13)*12/41,y=(n*f/100-13)*20/41;
    return "13 组强牌全跟。比起过牌，下 12 的增量为 "+amount(x)+" bb，下 20 的增量为 "+amount(y)+" bb。";
  });
  lab("16","这次长考有多大分量",[["诈唬时的长考率",0,100,60,"%"],["价值下注时的长考率",0,100,30,"%"]],(a,b)=>{
    if(a+b===0) return "两种牌都不会长考，模型解释不了这次观察。";
    const q=3*a/(3*a+9*b);
    return "原范围有 3 组诈唬和 9 组价值。看到长考后，诈唬占 "+pct(q)+"。跟 80 争 240，跟注期望值为 "+amount(240*q-80)+" bb。";
  });
  lab("19","只改奖金，不动筹码",[["冠军占奖池",50,100,60,"%"],["估计跟注胜率",0,100,67.37,"%",0.01]],(first,e)=>{
    const value=(x,y)=>(x/40)*first+(4/40*x/36+y/40*x/(40-y))*(100-first);
    const d=value(10,26),w=value(23,13);
    return "亚军得 "+(100-first)+"%，季军无奖。没有平局时，跟注门槛 "+pct(d/w)+"。按 100 个奖金单位计，跟注相对弃牌的奖金期望变化为 "+amount(w*e/100-d)+"。";
  });
  const mq=matchMedia("(max-width:920px)");
  function menu(open) {
    open=Boolean(open && mq.matches);
    document.body.classList.toggle("menu-on",open);
    one("#shade").hidden=!open;
    one("#menu").setAttribute("aria-expanded",String(open));
  }
  one("#menu").onclick=()=>menu(!document.body.classList.contains("menu-on"));
  one("#shade").onclick=()=>menu(false);
  mq.addEventListener("change",()=>menu(false));
  document.addEventListener("keydown",e=>{if(e.key==="Escape")menu(false)});
  let size=Number(load("size"))||18;
  function resize(delta){
    size=Math.max(15,Math.min(24,size+delta));
    document.documentElement.style.setProperty("--size",size+"px");
    save("size",size);
  }
  resize(0);
  one("#minus").onclick=()=>resize(-1);
  one("#plus").onclick=()=>resize(1);
  const input=one("#find"),results=one("#results");
  input.oninput=()=>{
    const q=input.value.trim().toLowerCase();
    one("nav").hidden=!!q;
    results.hidden=!q;
    results.replaceChildren();
    if(!q)return;
    pages.slice(1).forEach(article=>{
      const text=article.textContent.replace(/\s+/g," ");
      const i=text.toLowerCase().indexOf(q);
      if(i<0)return;
      const link=document.createElement("a"),small=document.createElement("small");
      link.href="#"+article.dataset.page;
      link.textContent=article.querySelector("h1").textContent;
      small.textContent="…"+text.slice(Math.max(0,i-14),i+q.length+25)+"…";
      link.append(small);
      results.append(link);
    });
    if(!results.childElementCount)results.textContent="没有找到，试试更短的词。";
  };
  let current;
  function progress(){
    const length=document.documentElement.scrollHeight-innerHeight;
    one("#progress").style.width=(length>0?Math.min(100,100*scrollY/length):0)+"%";
  }
  function go(){
    const next=byId(location.hash.slice(1))||pages[0];
    current=next;
    pages.forEach(p=>p.hidden=p!==current);
    const id=current.dataset.page;
    const active=one('nav a[href="#'+id+'"]');
    all("nav a").forEach(a=>a.removeAttribute("aria-current"));
    if(active){
      active.setAttribute("aria-current","page");
      if(!mq.matches) one("aside").scrollTop=Math.max(0,active.offsetTop-155);
    }
    if(id!=="home") save("last",id);
    const last=byId(load("last"));
    if(last && last.dataset.page!=="home"){
      one("#resume").href="#"+last.dataset.page;
      one("#resume").textContent="继续读《"+last.querySelector("h1").textContent+"》";
      one("#resume").hidden=false;
    }
    document.title=current.querySelector("h1").textContent+(id==="home"?" · 德州扑克的数学与决策":" · 从一手牌开始");
    menu(false);
    scrollTo(0,0);
    progress();
  }
  document.addEventListener("click",e=>{
    const a=e.target.closest('a[href^="#"]');
    if(!a)return;
    const q=input.value.trim().toLowerCase();
    const fromSearch=results.contains(a);
    if(fromSearch){
      e.preventDefault();
      history.pushState(null,"",a.hash);
      go();
      const hit=[...current.querySelectorAll("h1,h2,h3,p,tr,pre,li")].find(t=>t.textContent.toLowerCase().includes(q));
      if(hit){
        const d=hit.closest("details"); if(d)d.open=true;
        hit.scrollIntoView({block:"center"});
        hit.animate([{backgroundColor:"#f1dfa9"},{backgroundColor:"transparent"}],{duration:2400});
      }
    } else if(location.hash===a.hash)go();
    if(q){input.value="";input.oninput()}
    menu(false);
  });
  window.addEventListener("hashchange",go);
  window.addEventListener("scroll",progress,{passive:true});
  window.addEventListener("resize",progress);
  let collapsed=[];
  window.addEventListener("beforeprint",()=>{collapsed=all("details:not([open])");collapsed.forEach(d=>d.open=true)});
  window.addEventListener("afterprint",()=>collapsed.forEach(d=>d.open=false));
  if("scrollRestoration" in history)history.scrollRestoration="manual";
  go();
})();
