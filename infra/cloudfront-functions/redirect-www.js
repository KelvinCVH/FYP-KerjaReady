const SITE_URL = "https://kerjaready.me";
const WWW_HOST = "www.kerjaready.me";

function queryString(querystring) {
  const parts = [];
  Object.keys(querystring).forEach((key) => {
    const entry = querystring[key];
    (entry.multiValue || [entry]).forEach((item) => parts.push(`${key}=${item.value}`));
  });
  return parts.length > 0 ? `?${parts.join("&")}` : "";
}

function handler(event) {
  const request = event.request;
  const host = request.headers.host ? request.headers.host.value.toLowerCase() : "";
  if (host !== WWW_HOST) {
    return request;
  }
  return {
    statusCode: 301,
    statusDescription: "Moved Permanently",
    headers: {
      location: { value: `${SITE_URL}${request.uri}${queryString(request.querystring)}` },
    },
  };
}
