// Clash Verge 全局扩展脚本：为 Meta Muse 单独分流美国节点，同时锁定抖音与视频号强制直连
function main(config) {
  const allProxies = (config.proxies || []).map(p => p.name);
  const usProxies = allProxies.filter(n => /美国|US|United States|洛杉矶|硅谷|圣何塞|纽约/i.test(n));
  const candidates = usProxies.length > 0 ? usProxies : allProxies;

  config["proxy-groups"] = config["proxy-groups"] || [];
  config["proxy-groups"].unshift({
    name: "🎬 Muse专用",
    type: "select",
    proxies: candidates.length > 0 ? candidates : ["PROXY"]
  });

  const customRules = [
    "DOMAIN-SUFFIX,muse.ai,🎬 Muse专用",
    "DOMAIN-SUFFIX,meta.ai,🎬 Muse专用",
    "DOMAIN-SUFFIX,meta.com,🎬 Muse专用",
    "DOMAIN-SUFFIX,fbcdn.net,🎬 Muse专用",
    "DOMAIN-SUFFIX,facebook.com,🎬 Muse专用",
    "DOMAIN-SUFFIX,instagram.com,🎬 Muse专用",
    "DOMAIN-SUFFIX,douyin.com,DIRECT",
    "DOMAIN-SUFFIX,channels.weixin.qq.com,DIRECT"
  ];
  config.rules = [...customRules, ...(config.rules || [])];
  return config;
}
