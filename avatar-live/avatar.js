'use strict';
const $ = (id) => document.getElementById(id);
const history = [];
let ctx, playback, recorder, recordingTimer, busy = false;
const models = $('model'), status = $('status');
function controls() {
  const pending = !models.value || busy || !!recorder || !!playback;
  $('send').disabled = pending;
  $('mic').disabled = !models.value || busy || !!playback;
  $('stop').disabled = !playback;
}
function append(who, message) {
  const item = document.createElement('p'), label = document.createElement('strong');
  label.textContent = who + ': ';
  item.append(label, document.createTextNode(message));
  $('log').append(item);
  $('log').scrollTop = $('log').scrollHeight;
}
function describe(message) { status.textContent = message; }
async function api(path, body) {
  const headers = {'X-Standby-Avatar': '1'};
  if (!(body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(body);
  }
  const res = await fetch(path, {method:'POST', headers, body});
  if (!res.ok) throw Error((await res.json()).error);
  return res;
}
async function unlock() {
  ctx ||= new AudioContext();
  await ctx.resume();
}
function setMouth(open) {
  $('mouth').setAttribute('visibility', open > .12 ? 'visible' : 'hidden');
  $('closed').setAttribute('visibility', open > .12 ? 'hidden' : 'visible');
  $('mouth').setAttribute('ry', String(Math.max(1, open * 11)));
}
async function speak(text) {
  const res = await api('/speak', {text, voice:$('voice').value});
  const audio = await ctx.decodeAudioData(await res.arrayBuffer());
  const source = ctx.createBufferSource(), analyser = ctx.createAnalyser();
  analyser.fftSize = 512;
  source.buffer = audio;
  source.connect(analyser);
  analyser.connect(ctx.destination);
  const wave = new Float32Array(analyser.fftSize);
  let open = 0, frame = 0;
  return new Promise((resolve) => {
    playback = source;
    controls();
    describe('Speaking…');
    function render() {
      analyser.getFloatTimeDomainData(wave);
      let energy = 0;
      for (const sample of wave) energy += sample * sample;
      const level = Math.min(1, Math.max(0, Math.sqrt(energy / wave.length) * 5 - .045));
      open += (level - open) * (level > open ? .48 : .28);
      setMouth(open);
      frame = requestAnimationFrame(render);
    }
    source.onended = () => {
      cancelAnimationFrame(frame);
      source.disconnect();
      analyser.disconnect();
      playback = null;
      setMouth(0);
      controls();
      resolve();
    };
    source.start();
    render();
  });
}
async function turn(text) {
  if (!text.trim()) { describe('I didn’t catch that. Try again or type.'); return; }
  history.push({role:'user', content:text.trim().slice(0, 3000)});
  append('You', text);
  describe('Thinking…');
  let reply;
  try {
    reply = (await (await api('/chat', {model:models.value, messages:history.slice(-11)})).json()).text;
  } catch (err) {
    history.pop();
    throw err;
  }
  history.push({role:'assistant', content:reply});
  if (history.length > 12) history.splice(0, history.length - 12);
  append('Christina', reply);
  describe('Preparing speech…');
  await speak(reply);
  describe('Ready');
}
function failed(err) { describe(err.message || 'Something went wrong.'); }
$('chat').addEventListener('submit', async (event) => {
  event.preventDefault();
  const input = $('text');
  if (busy || recorder || !input.value.trim() || !models.value) return;
  const text = input.value;
  busy = true; controls();
  try { await unlock(); input.value = ''; await turn(text); }
  catch (err) { failed(err); }
  finally { busy = false; controls(); }
});
$('mic').addEventListener('click', async () => {
  if (recorder) { if (recorder.state === 'recording') recorder.stop(); return; }
  if (busy || !models.value) return;
  let stream;
  busy = true; controls();
  try {
    await unlock();
    stream = await navigator.mediaDevices.getUserMedia({audio:true});
    const rec = new MediaRecorder(stream);
    const chunks = [];
    rec.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data); };
    rec.onerror = () => { if (rec.state !== 'inactive') rec.stop(); };
    rec.onstop = async () => {
      clearTimeout(recordingTimer);
      stream.getTracks().forEach(track => track.stop());
      recorder = null;
      $('mic').textContent = 'Start mic';
      busy = true; controls();
      try {
        const format = rec.mimeType || 'audio/webm';
        const extension = format.includes('mp4') ? 'mp4' : format.includes('ogg') ? 'ogg' : 'webm';
        const data = new FormData();
        data.append('file', new Blob(chunks, {type:format}), 'recording.' + extension);
        describe('Transcribing…');
        await turn((await (await api('/transcribe', data)).json()).text);
      } catch (err) { failed(err); }
      finally { busy = false; controls(); }
    };
    rec.start();
    recorder = rec;
    $('mic').textContent = 'Stop & send';
    describe('Listening…');
    recordingTimer = setTimeout(() => { if (rec.state === 'recording') rec.stop(); }, 25000);
  } catch (err) {
    stream?.getTracks().forEach(track => track.stop());
    failed(err);
  } finally { busy = false; controls(); }
});
$('stop').addEventListener('click', () => playback?.stop());
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  setInterval(() => {
    if (document.hidden) return;
    $('irises').setAttribute('visibility','hidden');
    setTimeout(() => $('irises').setAttribute('visibility','visible'), 110);
  }, 5600);
}
fetch('/models').then(async (res) => {
  const data = await res.json();
  if (!res.ok) throw Error(data.error);
  for (const model of data.models) models.add(new Option(model,model));
  describe(models.value ? 'Ready' : 'No local models found. Restart Standby and reload.');
}).catch(failed).finally(controls);
