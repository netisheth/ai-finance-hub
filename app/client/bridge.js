'use strict';

// Minimal Streamlit component protocol. The component and app are served by
// the same origin. Ignore other frames, including unrelated browser extensions.
function emit(type, detail = {}) {
  window.parent.postMessage(
    { isStreamlitMessage: true, type: 'streamlit:' + type, ...detail },
    location.origin,
  );
}
function dispatchQuestion(value) {
  emit('setComponentValue', { value, dataType: 'json' });
}
let started = false;
window.addEventListener('message', (event) => {
  if (
    event.source !== parent ||
    event.origin !== location.origin ||
    event.data?.type !== 'streamlit:render'
  )
    return;
  const { demo, reply } = event.data.args;
  if (!started) {
    startDashboard(demo);
    started = true;
  }
  if (reply) receiveReply(reply);
});
emit('componentReady', { apiVersion: 1 });
emit('setFrameHeight', { height: 900 });
