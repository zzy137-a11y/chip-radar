// This function is injected only after an explicit click. Keep it self-contained.
function scanPage() {
  const sites = {
    'www.zhipin.com': ['BOSS直聘', /^\/job_detail\/[\w-]+\.html$/, /^\/web\/geek\/jobs\/?$|^\/(?:web\/geek\/)?job\/|^\/(?:zhaopin|c\d+)/],
    'www.liepin.com': ['猎聘', /^\/(?:job|a)\/\d+\.shtml$/, /^\/(?:zhaopin|city-|s\/)/],
    'www.nowcoder.com': ['牛客', /^\/jobs\/detail\/\d+\/?$/, /^\/jobs\//],
    'www.shixiseng.com': ['实习僧', /^\/intern\/inn_[\w-]+$/, /^\/interns/]
  };
  const site = sites[location.host];
  if (location.protocol !== 'https:' || !site) return {error:'请先打开支持的招聘平台职位列表或详情页。'};
  const [source, detail, listing] = site;
  const single = detail.test(location.pathname);
  const grid=source==='BOSS直聘' && !single && (
    /^\/(?:index\.html|web\/geek\/(?:index|recommend|job-recommend)\/?)?$/.test(location.pathname) ||
    (/^\/(?:[a-z]{2,20}|c\d+)\/?$/i.test(location.pathname) && /精选职位|最新职位/.test(document.body.innerText))
  );
  if (!single && !grid && !listing.test(location.pathname)) return {error:'请进入职位列表或职位详情后再试。'};
  const visible = el => el && el.getClientRects().length && getComputedStyle(el).visibility === 'visible';
  const first = (root, selectors) => {
    for (const selector of selectors.split(',')) {
      const el = [...root.querySelectorAll(selector)].find(visible);
      if (el?.innerText?.trim()) return el.innerText.trim().split('\n')[0].slice(0,100);
    }
    return '';
  };
  if (/安全验证|访问过于频繁|请完成验证|滑动验证|请先登录|扫码登录/.test(document.body.innerText.slice(0,600)))
    return {error:'请在原页面自行完成登录或验证后重试。'};
  // Some BOSS layouts put the company and city outside the title box.
  // Never extend to a parent containing a different posting.
  function bossCard(link) {
    let card=link;
    for (let el=link.parentElement,depth=0; el && depth<9; el=el.parentElement,depth++){
      if (el.matches('ul,ol,body,main,[role=list]')) break;
      const anchors=el.querySelectorAll('a[href*="/job_detail/"]');
      if ([...anchors].some(a=>a.pathname!==link.pathname && detail.test(a.pathname))) break;
      card=el;
      if (el.matches('li,[role=listitem],.job-card-wrapper,.job-card-wrap,.job-card-pc-container')) break;
    }
    return card;
  }
  function bossFields(card) {
    const clean = s => (s||'').trim().replace(/^(?:公司名称|公司|企业名称)[：:]\s*/, '');
    const plausible = s => s.length>=2 && s.length<=80 &&
      !/先生|女士|招聘者|招聘经理|人事|人力资源|猎头|招聘专员|HRBP|\bHR\b|实习|学历|本科|硕士|博士|大专|工作地点|天\s*[/／]|个月|元[/／]|立即沟通|在线|活跃|融资|上市公司|[·•@<>]|\d{7}|\d+人/i.test(s);
    let company='';
    for (const selector of ['.company-name','.company-info .name','.company-box .name','.company-name a','.boss-name-company','.company-info h3','.company-name-text',
      '.company-title','.job-company','.company-text','.company-info .name','.company-logo img[alt]',
      'a[href*="/gongsi/"]','[class*="company-name"]','[class*="brand-name"]','.company a','.company']) {
      for (const el of card.querySelectorAll(selector)) {
        if (!visible(el)) continue;
        const label=clean(el.innerText?.split('\n')[0] || el.alt);
        const full=clean(el.title);
        if (full && full.startsWith(label.replace(/(?:\.{3}|…)$/,'')) && plausible(full)) company=full;
        else if (plausible(label)) company=label;
        if (company) break;
      }
      if (company) break;
    }
    let place=first(card,'.job-area,.job-area-text,.company-location,.company-address,.job-info .area,.job-card-footer .area,.job-card-footer .city,.job-card-footer .address,.job-address,.job-location,.job-address-text,.job-card-location,.job-card-area,.city,.location,.address,.job-area-wrapper,[class*="job-area"],[class*="job-location"]');
    // Split visible inline labels as well as block-level text. Only accept
    // a bare city or a city followed by a district separator, never a company prefix.
    const text=card.innerText.trim();
    const locationPattern=/^(深圳|上海|北京|杭州|广州|南京|成都|苏州|武汉|西安|合肥|长沙|厦门)(?:市)?(?:\s*[·•\-｜|]\s*[^ \n]+|\s+[\u4e00-\u9fa5]{2,8}区)?$/;
    const labels=[...card.querySelectorAll('span,div,p,a,b,em,h3,h4,strong')]
      .filter(el=>!el.childElementCount && visible(el)).map(el=>clean(el.innerText)).filter(Boolean);
    const cityIndex=labels.findLastIndex(s=>locationPattern.test(s));
    if (!place && cityIndex>=0) place=labels[cityIndex];
    const tail=text.match(/(?:学历不限|本科及以上|硕士及以上|本科|硕士|博士|大专|研究生|专科)\s*([^\n]{2,65}?)\s*(深圳|上海|北京|杭州|广州|南京|成都|苏州|武汉|西安|合肥|长沙|厦门)(?:市)?(?:\s*[·•\-｜|][^\n]*)?(?:\n|$)/);
    if (!place && tail) place=tail[2];
    if (!place) place=text.split('\n').map(s=>s.trim()).reverse().find(s=>locationPattern.test(s)) || '';
    if (!company && tail && plausible(clean(tail[1]))) company=clean(tail[1]);
    if (!company && cityIndex>0) {
      const before=labels[cityIndex-1];
      if (plausible(before) && !locationPattern.test(before) &&
          (/^(?:学历不限|本科|硕士|博士|大专|研究生|专科)(及以上)?$/.test(labels[cityIndex-2]||'') ||
           /(?:科技|电子|公司|半导体|芯片|集团|微电子)$/.test(before) ||
           [...card.querySelectorAll('[class*="footer"],[class*="company"]')].some(el=>el.innerText.includes(before) && el.innerText.includes(labels[cityIndex]))))
        company=before;
    }
    return {company,place};
  }
  const items = new Map();
  let count = 0, noIntern=0;
  const cards = single ? [null] : [...document.links].filter(a =>
    visible(a) && a.origin===location.origin && detail.test(a.pathname));
  const candidates=cards.map(link=>({link}));
  if (source==='BOSS直聘' && !single) {
    // Some home cards open through a click handler and expose no detail URL.
    // Preview those separately. Never invent a URL or link them to the home page.
    const roots=new Set();
    for (const el of document.querySelectorAll('li,.job-card,.job-card-box,.job-card-wrapper,.job-card-wrap,.job-item,.job-list-item,.job-card-pc-container,[role=listitem],.job-name,.job-title')){
      if (!visible(el)) continue;
      const root=el.matches('.job-name,.job-title') ?
        el.closest('li,.job-card,.job-card-wrapper,.job-card-wrap,.job-item,.job-list-item,[role=listitem]') || el.parentElement?.parentElement : el;
      if (!root || root.closest('a[href*="/job_detail/"]') || root.querySelector('a[href*="/job_detail/"]')) continue;
      if (!root.querySelector('.job-name,.job-title,.job-title-text,h3,.job-info .name,.job-card-header .name') ||
          root.querySelectorAll('.job-name,.job-title').length>1) continue;
      if (![...roots].some(other=>other.contains(root))) roots.add(root);
    }
    for(const root of roots) candidates.push({root});
  }
  const seen=new Set();
  for (const {link,root:unlinked} of candidates) {
    const url = unlinked ? '' : location.origin + (link?.pathname || location.pathname);
    if (url && seen.has(url)) continue;
    if (url) seen.add(url);
    const root = unlinked || (single ? document.querySelector('.job-banner,.job-header,.job-title-box,.job-detail-header,.job-info-header,main') || document.body :
      source==='BOSS直聘' ? bossCard(link) : link.closest('li,.job-card-wrapper,.job-card-wrap,.job-card-box,.job-card,.job-list-item,.intern-wrap,.intern-item,.job-item,.job-card-pc-container') || link);
    if (root.innerText.length > 2000 && !single) continue;
    count++;
    const heading = source==='BOSS直聘' && single && document.title.match(/「(\S+)\s+(.+?)招聘」[-_](.+?)招聘-BOSS直聘/);
    const gridTitle=(grid || unlinked) && [...root.querySelectorAll('.job-name,.job-title,.job-title-text,.job-info .name,.job-card-header .name,h3')].find(visible);
    const label=gridTitle?.innerText?.trim().split('\n')[0] || link?.innerText.trim().split('\n')[0] || '';
    const full=gridTitle?.title || link?.title || '';
    const gridName=(grid || unlinked) && label && full.startsWith(label.replace(/(?:…|\.{3})$/,'')) ? full : '';
    const title = gridName || ((grid || unlinked) && label) || first(root,'.job-name,.job-title,.intern-name,.job-title-text,h1') ||
      heading?.[2] || link?.innerText.trim().split('\n')[0] || '';
    if (!single && !/实习|intern|天\s*[/／]\s*周/i.test(title+' '+root.innerText)) { noIntern++; continue; }
    const boss = !single && source==='BOSS直聘' ? bossFields(root) : null;
    const company = boss ? boss.company : first(root,'.company-name,.company-info h3,.job-company,.company-title,.com-name,.company-name-text,.company-text,.company a,.company') ||
      heading?.[3] || (single ? first(document,'.sider-company .company-info a,.sider-company .company-name,.company-info .name') : '');
    const place = boss ? boss.place : first(root,'.job-area,.job-area-wrapper,.job-address,.job-location,.job-address-text,.job-area-text,.city,.address,.location,.job-limit p span:first-child') || heading?.[1] || '';
    const text = root.innerText.split(/职位描述|岗位职责|职位介绍|相关推荐|相似职位/)[0].slice(0,550);
    const date = text.match(/(?:发布时间|发布日期|发布于)\s*[：:]?\s*(20\d\d)[年./-](\d{1,2})[月./-](\d{1,2})/);
    const days = text.match(/\d\s*天\s*[/／]\s*周/);
    const months = text.match(/\d{1,2}\s*个月/);
    const intern = /实习|(?:^|\W)intern(?:ship)?\b/i.test(title) || /(?:^|\s)实习(?:生)?(?:\s|$)/.test(text) || !!(days && months);
    const city = [...new Set(place.match(/深圳|上海/g)||[])].join(' / ');
    if (place && !city && /杭州|北京|广州|南京|成都|苏州|武汉|西安|合肥|长沙|厦门/.test(place)) continue;
    if (!single && (!intern || !title)) { if(!intern) noIntern++; continue; }
    const closed = /已结束|已下线|已关闭|已下架|停止招聘/.test(text);
    const degree=text.match(/学历不限|本科及以上|硕士及以上|博士|硕士|本科|大专/)?.[0] || '';
    const salary=text.match(/\d{2,4}(?:\s*[-~至]\s*\d{2,4})?\s*元\s*[/／]\s*天/)?.[0] || text.match(/\d{1,2}(?:\.\d+)?\s*[-–~]\s*\d{1,2}(?:\.\d+)?\s*K(?:·\d+薪)?|\d{4,5}(?:-\d{4,5})?元[/／]月/i)?.[0] || '';
    items.set(url || 'preview-'+count,{url,source,title,company,city,intern,closed,
      duration:[days?.[0],months?.[0],degree,salary].filter(Boolean).join(' · '),
      published:date ? [date[1],date[2].padStart(2,'0'),date[3].padStart(2,'0')].join('-') : ''});
  }
  // Bind the visible description to one posting only. A stale selection is
  // safer to leave unmatched than to attach to a newly selected company.
  let warning='';
  if(source==='BOSS直聘'){
    const desc=[...document.querySelectorAll('.job-sec-text,.job-detail-section .text,.job-description,.job-desc,.job-detail-content .text,.job-detail-body .text,.job-sec .text,[class*="job-description"]')]
      .filter(el=>visible(el) && !el.closest('.recommend-list,.job-recommend,.similar-jobs') && el.innerText.trim().length>=8);
    const box=desc.find(el=>!desc.some(other=>other!==el && el.contains(other)));
    if(box){
      const pane=box.parentElement.closest('.job-detail-container,.job-detail-box,.job-detail-wrap,.job-detail-panel,.job-detail,.job-detail-content,.job-detail-right,.job-detail-card,[class*="job-detail-container"]');
      const norm=s=>(s||'').normalize('NFKC').replace(/\s+/g,'').toLowerCase();
      const active=[...document.querySelectorAll('li.active,li.selected,.job-card-wrapper.active,.job-card-box.active,.job-card.active,[aria-selected=true]')]
        .filter(visible).map(el=>el.querySelector('a[href*="/job_detail/"]')).filter(Boolean);
      const selected=new Set(active.map(a=>a.origin+a.pathname));
      let target=single?items.get(location.origin+location.pathname):null;
      if(!single && pane){
        const title=first(pane,'.job-title .job-name,.job-name,.job-title,h1,.job-detail-header .name');
        const company=first(pane,'.company-name,.company-info .name,.company-info h3,.company-title,.company-name-text');
        const direct=[...pane.querySelectorAll('a[href*="/job_detail/"]')].filter(a=>
          visible(a)&&a.origin===location.origin&&detail.test(a.pathname)&&!a.closest('.recommend-list,.similar-jobs'));
        const urls=new Set(direct.map(a=>a.origin+a.pathname));
        const matches=[...items.values()].filter(j=>j.url && norm(title)===norm(j.title)
          && (!company || !j.company || norm(company)===norm(j.company))
          && (!selected.size || selected.has(j.url)) && (!urls.size || urls.has(j.url)));
        if(matches.length===1 && selected.size<=1 && urls.size<=1 &&
           (selected.size || urls.size || (company && matches[0].company))) {
          target=matches[0];
          if(!target.company)target.company=company;
        }
      }
      if(!target) warning='详情与卡片尚未匹配，未附加正文。等页面加载完成或打开独立详情页再试。';
      else {
        const text=box.innerText.split(/相似职位|猜你喜欢|工作地址|公司介绍|感兴趣的职位|工商信息|其他职位|看过该职位/)[0]
          .split('\n').map(line=>line.trim()).filter(l=>l && !/微信|电话|邮箱|联系方式|简历投递|联系我|QQ[:：]|@|https?:|1[3-9]\d{9}/i.test(l))
          .join('\n').slice(0,5000);
        const split=text.search(/任职(?:要求|资格|条件)|岗位要求|职位要求|任职标准|招聘要求|Qualifications|Requirements/i);
        target.duties=(split<0?text:text.slice(0,split)).replace(/^(?:职位描述|工作职责|岗位职责|岗位描述)[：:\s]*/,'').trim();
        target.requirements=split<0?'':text.slice(split).replace(/^[^：:\n]{1,18}[：:\n]\s*/,'').trim();
        target.detail=true;
        if(pane && !single && !target.city){
          const loc=first(pane,'.job-location,.job-area,.job-address,.job-position,.job-limit span:first-child');
          target.city=[...new Set(loc.match(/深圳|上海/g)||[])].join(' / ');
        }
      }
    }
  }
  return {count,noIntern,items:[...items.values()].sort((a,b)=>Number(!!b.detail)-Number(!!a.detail)),single,warning};
}

function techTags(j){
  const text=[j.title,j.duties,j.requirements].join(' ');
  return ['SystemVerilog','Verilog','VHDL','UVM','RTL','AXI','AHB','APB','AMBA','RISC-V','SoC','FPGA',
    'ASIC','CPU','GPU','NPU','DDR','PCIe','STA','CDC','DFT','Lint','VCS','Verdi','Chisel','Tcl','Python','微架构','综合','时序分析','低功耗']
    .filter(tag=>new RegExp('(?<![a-z])'+tag.replace('SystemVerilog','System\\s*Verilog').replace('RISC-V','RISC[- ]?V')+'(?![a-z])','i').test(text));
}

function classify(title) {
  if (/销售|模拟电路|射频|品牌|知识产权|网安|安全运营|运维|软件|算法工程师|编译器|固件|驱动|UI设计|机械|专利|software|marketing|firmware/i.test(title)) return '';
  if (!/数字\s*(?:IC|设计|芯片|逻辑|电路|前端|验证|实现|集成电路)|芯片.{0,6}(?:设计|验证|前端|开发|DFT)|IC设计|处理器设计|逻辑设计|微架构|AI芯片|GPUIP|IP设计|IP验证|全定制存算|芯片架构|集成电路设计|逻辑验证|处理器微架构|数字逻辑|芯片开发|(?<![a-z])(?:RTL|SoC|ASIC|FPGA|CPU|GPU|NPU|RISC-V|DDR|digital design|digital IC|design verification)(?![a-z])/i.test(title)) return '';
  return /验证|后端|中端|物理实现|ESL建模|DFT|FPGA|综合|verification|physical design|数字实现/i.test(title)?'相关方向':'核心设计';
}

function safeDate(value) {
  if (!/^\d{4}-\d\d-\d\d$/.test(value)) return '';
  const date = new Date(value+'T00:00:00Z');
  return Number.isFinite(+date) && date.toISOString().slice(0,10)===value && +date<=Date.now()+28800000 ? value : '';
}
