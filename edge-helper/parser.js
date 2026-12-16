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
  if (!single && !listing.test(location.pathname)) return {error:'请进入职位列表或职位详情后再试。'};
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
  const items = new Map();
  let count = 0;
  const cards = single ? [null] : [...document.links].filter(a =>
    visible(a) && a.origin===location.origin && detail.test(a.pathname));
  for (const link of cards) {
    const path = link?.pathname || location.pathname;
    const url = location.origin + path;
    if (items.has(url)) continue;
    const root = single ? document.querySelector('.job-banner,.job-header,.job-title-box,.job-detail-header,.job-info-header,main') || document.body :
      link.closest('li,.job-card-wrapper,.job-card-wrap,.job-card-box,.job-card,.job-list-item,.intern-wrap,.intern-item,.job-item,.job-card-pc-container') || link;
    if (root.innerText.length > 2000 && !single) continue;
    count++;
    const heading = source==='BOSS直聘' && single && document.title.match(/「(\S+)\s+(.+?)招聘」[-_](.+?)招聘-BOSS直聘/);
    const title = first(root,'.job-name,.job-title,.intern-name,.job-title-text,h1') ||
      heading?.[2] || link?.innerText.trim().split('\n')[0] || '';
    const company = first(root,'.company-name,.company-info h3,.job-company,.company-title,.com-name,.company-name-text,.company-text,.company a,.company') ||
      heading?.[3] || (single ? first(document,'.sider-company .company-info a,.sider-company .company-name,.company-info .name') : '');
    const place = first(root,'.job-area,.job-area-wrapper,.job-address,.job-location,.job-address-text,.job-area-text,.city,.address,.location,.job-limit p span:first-child') || heading?.[1] || '';
    const text = root.innerText.split(/职位描述|岗位职责|职位介绍|相关推荐|相似职位/)[0].slice(0,550);
    const date = text.match(/(?:发布时间|发布日期|发布于)\s*[：:]?\s*(20\d\d)[年./-](\d{1,2})[月./-](\d{1,2})/);
    const days = text.match(/\d\s*天\s*[/／]\s*周/);
    const months = text.match(/\d{1,2}\s*个月/);
    const intern = /实习|(?:^|\W)intern(?:ship)?\b/i.test(title) || /(?:^|\s)实习(?:生)?(?:\s|$)/.test(text) || !!(days && months);
    const city = [...new Set(place.match(/深圳|上海/g)||[])].join(' / ');
    if (place && !city && /杭州|北京|广州|南京|成都|苏州|武汉|西安|合肥|长沙|厦门/.test(place)) continue;
    if (!single && (!intern || !title)) continue;
    const closed = /已结束|已下线|已关闭|已下架|停止招聘/.test(text);
    items.set(url,{url,source,title,company,city,intern,closed,
      duration:[days?.[0],months?.[0]].filter(Boolean).join(' · '),
      published:date ? [date[1],date[2].padStart(2,'0'),date[3].padStart(2,'0')].join('-') : ''});
  }
  return {count,items:[...items.values()],single};
}

function classify(title) {
  if (/销售|模拟电路|射频|品牌|知识产权|网安|安全运营|运维|软件|算法工程师|编译器|固件|驱动|UI设计|机械|专利|software|marketing|firmware/i.test(title)) return '';
  if (!/数字\s*(?:IC|设计|芯片|逻辑|电路|前端|验证|实现|集成电路)|芯片.{0,6}(?:设计|验证|前端|开发|DFT)|IC设计|处理器设计|逻辑设计|微架构|AI芯片|GPUIP|IP设计|IP验证|全定制存算|(?<![a-z])(?:RTL|SoC|ASIC|FPGA|CPU|GPU|NPU|RISC-V|DDR|digital design|digital IC|design verification)(?![a-z])/i.test(title)) return '';
  return /验证|后端|中端|DFT|FPGA|综合|verification|physical design|数字实现/i.test(title)?'相关方向':'核心设计';
}

function safeDate(value) {
  if (!/^\d{4}-\d\d-\d\d$/.test(value)) return '';
  const date = new Date(value+'T00:00:00Z');
  return Number.isFinite(+date) && date.toISOString().slice(0,10)===value && +date<=Date.now()+28800000 ? value : '';
}
