# 芯职雷达 · 原 41 个入口逐项复测

2026-12-16 北京时间。按 Cloud 2.1 的配置顺序逐项访问，结合该版本 Actions 运行记录与 Cloud 2.2 修复后的公开页面补查。链接指向原入口，调整后的地址见 config/config.json。各项只说明抽查时实际读到的内容，未匹配不代表该公司没有实习。

|序号|原入口|抽查结果|证据与处理|
|---:|---|---|---|
|1|[华为海思](https://career.huawei.com/cn/campus-recruitment-job-list?recruitmentType=INTERN)|受限|robots 未允许或未能读取，本轮未取得岗位。|
|2|[字节跳动](https://jobs.bytedance.com/campus/position?keywords=%E8%8A%AF%E7%89%87)|有匹配|官网实习详情列出深圳，IP 设计、SoC 设计两条。多词复查排除了仅上海、北京等地的岗位。|
|3|[睿思芯科](https://rivai-ic.com.cn/careers)|入口问题|原链接转向 overview 企业介绍页，未发现岗位详情。|
|4|[清微智能](https://tsingmicro.zhiye.com/campus/jobs)|有列表|静态仅标题。渲染后页面标示 49 个职位，深圳数字前端条目是全职。|
|5|[云豹智能](https://www.jaguarmicro.com/contact.html)|入口问题|加入我们实际是联系方式和地址，无岗位列表。|
|6|[芯网动力](https://www.sidynamic.com/recruitment.html)|有列表|数字验证等标注应届校招，未见明确实习。|
|7|[摩尔线程](https://www.mthreads.com/jobs)|有列表|原为介绍页。改到摩尔线程招聘系统，显示 64 个职位，抽查首屏均未识别为深圳目标实习。|
|8|[中兴微电子](https://app.mokahr.com/campus-recruitment/sanechips/102705)|入口问题|原请求 302，渲染后显示 2027 校招及总数，未获取目标详情。|
|9|[瑞芯微](https://www.rock-chips.com/a/cn/jobs/xiaoyuanzhaopin/index.html)|入口问题|有实习生招聘和邮箱，静态未取得具体职位。|
|10|[芯海科技](https://chipsea.zhiye.com/jobs)|有列表|改到实习列表后有两条。数字设计在合肥，数字验证在成都。|
|11|[星宸科技](https://sigmastar.zhiye.com/campus/jobs)|有列表|渲染后可读，当前看到的校招条目标为全职。|
|12|[汇顶科技](https://www.goodix.com/zh/about_goodix/careers)|有列表|原链接未给出岗位。改到职位申请页，公开页列 4 条，未见实习标识。|
|13|[紫光同创](https://campus.51job.com/Pango/job.html)|受限|robots 未允许或未能读取。|
|14|[大普微](https://app.mokahr.com/campus-recruitment/dapustor/54046)|入口问题|原请求 302，渲染后有深圳职位数量，没有取得对应实习详情。|
|15|[国民技术](https://nsingtech.jobs.feishu.cn/campus/position/list)|有列表|飞书列表可读取，当前看到的是正式招聘，描述出现 RTL 不能作为实习证据。|
|16|[大疆](https://apply.careers.dji.com/social-recruitment/dji/168240)|有列表|渲染后有实习详情链接，首屏为备件计划、服务站点运营等非目标职位。|
|17|[爱协生](https://www.aixiesheng.com/sss)|有列表|深圳数字 IC 设计可读，但实习经验要求不能证明是实习岗。|
|18|[敦泰科技](https://focaltech-electronics.com/zh-CN/University/index)|有列表|数字 IC 标明 2027 届应届生，未明确是实习。|
|19|[元始智能](https://www.rwkvos.com/careers/job?id=110)|有列表|原 id=110 显示不存在，已换开放岗位页。可见算法实习，非数字前端。|
|20|[一生一芯](https://ysyx.oscc.cc/job/team.html)|有匹配|分段提取出 IC 后端设计实习生，工作地点北京、深圳、上海。归入相关方向。|
|21|[联发科](https://careers.mediatek.com/en/jobs?query=Shenzhen)|有列表|静态请求 307，渲染可见深圳职位，未找到目标实习。|
|22|[芯原股份](https://www.verisilicon.com/recruit/RecruitCampus.html)|入口问题|校招宣传和流程页，有往届文字，未获取实习详情。|
|23|[国芯微](https://nationalchip.zhiye.com/campus/jobs)|受限|本轮 robots 未允许或无法读取。此前渲染样本为校招全职，不据此推断本轮无岗位。|
|24|[华创微](https://hcmicro.zhiye.com/campus/jobs)|有列表|12 个岗位中可见 CPU、SoC 前端，但没有明确实习证据。|
|25|[帝奥微](https://dioo.zhiye.com/campus/jobs)|有列表|渲染显示 19 个职位，首屏主要是全职、模拟方向。|
|26|[兆芯](https://zhaoxin.zhiye.com/campus/jobs)|空列表|招聘页明确显示无任何在招职位，仅代表当前页面。|
|27|[奕斯伟](https://eswin.zhiye.com/campusXpfa)|有列表|改到实习页，芯片测试实习工作地点深圳，方向不匹配。|
|28|[纽创信安](https://osr-tech.jobs.feishu.cn/255687/position/list)|有列表|深圳数字 IC 工程师标注校招，未明确实习。|
|29|[Apple](https://jobs.apple.com/en-us/search?location=shenzhen-SHZ&team=internships-STDNT-INTRN)|受限|robots 未允许或未能读取。|
|30|[Arm](https://careers.arm.com/business/custom_fields.experiencelevel/intern/33099/5)|有候选|上轮发现 3 个详情候选，未核实符合深圳实习要求的岗位。|
|31|[新思科技](https://careers.synopsys.com/location/china-jobs/44408/1814991/2)|有候选|上轮发现 9 个详情候选，未核实符合深圳实习要求的岗位。|
|32|[AMD](https://careers.amd.com/students/)|入口问题|学生项目介绍页，未获取深圳实习详情。|
|33|[瑞萨电子](https://careers.smartrecruiters.com/RenesasElectronics)|受限|robots 未允许或未能读取。|
|34|[高通](https://careers.qualcomm.com/careers?query=Intern&location=Shenzhen)|受限|robots 未允许或未能读取。|
|35|[BOSS直聘](https://www.zhipin.com/web/geek/jobs?city=101280600&query=%E6%95%B0%E5%AD%97IC%E8%AE%BE%E8%AE%A1%E5%AE%9E%E4%B9%A0%E7%94%9F)|受限|搜索转到安全验证，停止访问。无可核实详情。|
|36|[猎聘](https://www.liepin.com/zhaopin/?dq=050090&key=%E6%95%B0%E5%AD%97IC%E8%AE%BE%E8%AE%A1%E5%AE%9E%E4%B9%A0%E7%94%9F)|受限|搜索结果跳转空白页。公开详情 1929708779 可以解析，企业名字含深圳但工作地点上海，排除。|
|37|[实习僧](https://www.shixiseng.com/interns?city=%E6%B7%B1%E5%9C%B3&keyword=%E6%95%B0%E5%AD%97IC%E8%AE%BE%E8%AE%A1%E5%AE%9E%E4%B9%A0%E7%94%9F)|有匹配|山东产研微电子数字芯片设计详情可读。仅有刷新日。小米另一个详情已下线。|
|38|[牛客](https://www.nowcoder.com/jobs/intern?query=%E6%B7%B1%E5%9C%B3%20%E6%95%B0%E5%AD%97IC%E8%AE%BE%E8%AE%A1%E5%AE%9E%E4%B9%A0%E7%94%9F)|受限|搜索页要求登录。单独抽查公开详情可读，深圳华为、阿里等样本已结束。未作为新增机会。|
|39|[锦鲤求职 · 深圳芯片实习](https://jinliqiuzhi.com/jobs/shenzhen/shixi/bandaoti-xinpian/)|有匹配|6 个列表条目中有量旋、字节、安克。小米原始官网已下线，另有软件和编译器方向。|
|40|[锦鲤求职 · 深圳数字前端](https://jinliqiuzhi.com/jobs/shenzhen/shuziqianduanshejishi/)|有匹配|混合校招和实习，字节 IP 与其他来源重复。补查第二页，不能把每个详情都算作实习。|
|41|[昕原半导体（招聘检索）](https://gdc.stu.edu.cn/Job/27115)|有列表|汕头大学就业页明确标注深圳数字设计工程师为全职，排除。|

## 新增线索与复核

官网与平台按岗位去重。新收录均为相关方向，未发现新的可核实核心前端线索。

- [一生一芯 · IC 后端设计实习生](https://ysyx.oscc.cc/job/team.html)
- [经纬恒润 · FPGA 实习生（博士专项）](https://app.mokahr.com/campus-recruitment/jingweihengrun/168294#/job/f336a4d6-36cc-4176-9710-4ec19bb3a44c)
- [安克创新 · 全定制存算电路实习生（涉及 Verilog 建模和 SRAM 存算）](https://anker-in.jobs.feishu.cn/campushirecn/position/7699688019418253595/detail)
- [小米集团 · 深圳 SoC 验证实习已下线](https://xiaomi.jobs.f.mioffice.cn/internship/position/7687577932026186011/detail)
- [量旋科技 · 官网确认 2026-11-12 发布](https://spinq.zhiye.com/intern/detail?jobAdId=159668fc-835b-44bd-b35a-63432942264e)

## 公开详情抽样

[猎聘上海岗位](https://www.liepin.com/job/1929708779.shtml) · [牛客华为](https://www.nowcoder.com/jobs/detail/118817) · [牛客阿里](https://www.nowcoder.com/jobs/detail/94139) · [实习僧小米](https://www.shixiseng.com/intern/inn_o9sxjhhfz1iy)。已结束和异地样本仅用于验证解析，未计入新增。
