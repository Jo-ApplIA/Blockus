import { proxyToBlockus } from "./_proxy.js";

export async function onRequestGet(context) {
  return proxyToBlockus(context);
}
