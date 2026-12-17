'use strict';
const $ = id => document.getElementById(id);
const message = text => $('msg').textContent=text;
const store = chrome.storage.local;
const key = j => 'job:'+j.url;
const read = async () => Object.entries(await store.get(null)).filter(([k])=>k.startsWith('job:')).map(([,v])=>v);
function node(parent,type,text='',cls=''){
  const el=document.createElement(type);
  el.textContent=text;
  el.className=cls;
  parent.append(el);
  return el;
}
function link(parent,j,text){
  const a=node(parent,'a',text);
  a.href=j.url;
  a.target='_blank';
  a.rel='noopener noreferrer';
}
function edit(parent,label,value){
  const box=node(parent,'label',label);
  const el=node(box,'input');
  el.type='text';
  el.maxLength=100;
  el.value=value;
  return el;
}
function check(parent,text,selected){
  const l=node(parent,'label',text);
  const el=document.createElement('input');
  el.type='checkbox';
  el.checked=selected;
  l.prepend(el);
  return el;
}
const entries=[];
async function scan(){
  $('scan').disabled=true;
  $('rows').replaceChildren();
  entries.length=0;
  $('actions').hidden=true;
  message('正在检查当前职位页…');
  try{
    const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
    if (!/^https:\/\/www\.(zhipin|liepin|nowcoder|shixiseng)\.com\//.test(tab?.url||'')){
      message('请在支持的招聘网站打开职位页，再点击扩展。');
      return;
    }
    const [{result}]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:scanPage});
    if(result.error){message(result.error);return}
    const saved=await store.get(null);
    let existing=0;
    for (const j of result.items){
      j.published=safeDate(j.published);
      if (j.closed || (!classify(j.title) && !result.single)) continue;
      const old=saved[key(j)];
      if(old){
        existing++;
        j.company ||= old.company;
        j.city ||= old.city;
      }
      const card=node($('rows'),'article');
      const bar=node(card,'div','','bar');
      const pick=check(bar,old?'已收录 · 选中可更新':j.source,!!j.url && !old && !!j.city && !!j.company && j.intern);
      if(j.url) link(bar,j,'查看原页 ↗');
      else node(bar,'span','原卡片未提供详情链接','meta');
      const title=edit(card,'职位',j.title);
      const company=edit(card,'公司',j.company);
      if(!j.company) company.placeholder='未识别公司，请核对原卡片后补全';
      const city=node(node(card,'label','工作地点　'),'select');
      for(const name of ['请选择','深圳','上海','深圳 / 上海'])node(city,'option',name);
      city.value=j.city==='上海 / 深圳'?'深圳 / 上海':j.city||'请选择';
      const manual=j.url?null:edit(card,'粘贴对应的 BOSS 职位详情链接后可保存','');
      if(manual) manual.placeholder='https://www.zhipin.com/job_detail/…';
      const confirm=j.intern?null:check(card,'已核实为实习岗位',false);
      node(card,'div',[classify(j.title)||'请核对方向',j.duration,j.published||'未公开发布日期','待核实'].filter(Boolean).join(' · '),'meta');
      entries.push({j,pick,title,company,city,confirm,manual});
    }
    $('actions').hidden=!entries.length;
    $('all').checked=entries.length>0 && entries.every(e=>e.pick.checked);
    message('检查 '+result.count+' 条，缺少实习标识 '+result.noIntern+' 条，候选 '+entries.length+' 条，已收录 '+existing+' 条。'+
      (entries.length?'请核对信息后保存。':'请打开单个职位详情再试。已结束或不匹配的岗位不会保存。'));
  }catch{ message('未能读取页面。请刷新职位页，再打开扩展。') }
  finally{$('scan').disabled=false}
}

async function save(){
  const picked=entries.filter(e=>e.pick.checked);
  if(!picked.length){message('请勾选要保存的岗位。');return}
  const saved=await store.get(null);
  const changes={};
  const today=new Date(Date.now()+28800000).toISOString().slice(0,10);
  for (const {j:original,title,company,city,confirm,manual} of picked){
    const j={...original};
    if(manual){
      const match=manual.value.trim().match(/^https:\/\/www\.zhipin\.com(\/job_detail\/[\w-]+\.html)(?:[?#].*)?$/);
      if(!match){message('请填写对应岗位的 BOSS 直聘详情链接，或取消勾选。');manual.focus();return}
      j.url='https://www.zhipin.com'+match[1];
    }
    if(changes[key(j)]){message('两条记录使用了相同的详情链接，请核对。');return}
    const name=title.value.trim(), org=company.value.trim();
    const category=classify(name);
    const invalid=!category?title:!org || /…|\.{3}/.test(org)?company:city.selectedIndex<=0?city:confirm&&!confirm.checked?confirm:null;
    if(invalid || /@|https?:|微信|电话|\d{8}|[<>]/i.test(name+org)){
      message('未保存。请核实芯片方向、公司全名、地点和实习属性，不要填入联系方式。');
      (invalid||company).focus();
      return;
    }
    const old=saved[key(j)];
    changes[key(j)]={url:j.url,source:j.source,title:name,company:org,city:city.value,category,
      status:'待核实',published:j.published||old?.published||'',duration:j.duration||old?.duration||'',
      first:old?.first||today,last:today};
  }
  await store.set(changes);
  const updated=Object.keys(changes).filter(k=>saved[k]).length;
  $('actions').hidden=true;
  $('rows').replaceChildren();
  message('已保存在本机，新增 '+(picked.length-updated)+' 条，更新 '+updated+' 条。');
}

let shown=[];
async function draw(){
  const q=$('q').value.trim().toLowerCase();
  shown=(await read()).filter(j=>j.city.includes($('city').value) &&
    [j.company,j.title,j.source,j.category].join(' ').toLowerCase().includes(q))
    .sort((a,b)=>b.published.localeCompare(a.published)||b.first.localeCompare(a.first));
  $('rows').replaceChildren();
  message(shown.length?'当前显示 '+shown.length+' 条':'未找到记录。请在招聘页点击扩展，预览并保存岗位。');
  $('export').disabled=!shown.length;
  for(const j of shown){
    const card=node($('rows'),'article');
    link(card,j,j.title+' ↗');
    node(card,'div',j.company+' · '+j.city);
    node(card,'div',[j.source,j.category,j.duration,j.status].filter(Boolean).join(' · '),'meta');
    const bar=node(card,'div','','bar');
    node(bar,'span',(j.published?'发布 '+j.published:'发布日期未知')+' · 收录 '+j.first,'meta');
    node(bar,'button','移除','remove').onclick=async()=>{
      if(window.confirm('从本机移除「'+j.title+'」？'))await store.remove(key(j));
    };
  }
}

function download(){
  const cols=['title','company','city','source','category','published','duration','status','first','last','url'];
  const rows=[['岗位','公司','地点','平台','方向','发布日期','实习要求','状态','首次收录','最近收录','链接'],...shown.map(j=>cols.map(k=>j[k]))];
  const cell=v=>'"'+(/^\s*[=+\-@]/.test(v)?"'":'')+v.replaceAll('"','""')+'"';
  const blob=new Blob(['\ufeff',rows.map(r=>r.map(cell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});
  const a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='芯职雷达-个人岗位.csv';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}

const dashboard='https://zzy137-a11y.github.io/chip-radar/';
function onDashboard(url){
  return url && url.split(/[?#]/)[0]===dashboard;
}
async function mergeBoard(){
  const [tab]=await chrome.tabs.query({active:true,currentWindow:true});
  if(!onDashboard(tab.url)) return message('请在芯职雷达网站打开助手。');
  const rows=(await read()).map(({company,title,city,source,category,published,first,last,url,duration})=>
    ({company,title,city,source,category,published,first,last,url,duration}));
  const [{result}]=await chrome.scripting.executeScript({
    target:{tabId:tab.id},args:[dashboard,rows],func:(base,data)=>{
      if(location.origin+location.pathname!==base)return;
      const target=document.getElementById('localBoard');
      if(!target)return;
      target.dataset.rows=JSON.stringify(data);
      target.dispatchEvent(new Event('chip-radar-preview'));
      delete target.dataset.rows;
      return target.textContent;
    }
  });
  message(result||'请刷新芯职雷达网站后重试。');
}
if($('scan')){
  $('merge').onclick=()=>mergeBoard().catch(()=>message('请重新打开扩展后重试。'));
  chrome.tabs.query({active:true,currentWindow:true}).then(([tab])=>{
    if(onDashboard(tab?.url)){
      $('bridge').hidden=false;
      $('scan').hidden=true;
      $('help').hidden=true;
    }
  });
  $('scan').onclick=scan;
  $('open').onclick=()=>chrome.runtime.openOptionsPage();
  $('save').onclick=()=>save().catch(()=>message('本机写入失败，请检查存储空间。'));
  $('all').onchange=()=>entries.forEach(e=>e.pick.checked=$('all').checked);
}else{
  $('q').oninput=draw;
  $('city').onchange=draw;
  $('export').onclick=download;
  chrome.storage.onChanged.addListener(draw);
  draw();
}
