/** Run every test in India's timezone (UTC+5:30), so any code that wrongly mixes UTC and local time fails. */
export function setup() {
  process.env.TZ = "Asia/Kolkata";
}
