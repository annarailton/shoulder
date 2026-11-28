const RECORDING_LIMIT_SECONDS = 10;

// Each attempt owns its stream and request. A new selection invalidates both.
export function createQuiz(render, getHeaders) {
  let attempt = null;
  const quiz = {
    phase: "ready",
    message: "",
    verdict: null,
    reset,
    record,
    submit,
  };

  function release(stream) {
    stream?.getTracks().forEach(track => track.stop());
  }

  function reset() {
    const previous = attempt;
    attempt = null;
    if (previous) {
      clearTimeout(previous.timer);
      previous.controller.abort();
      if (previous.recorder?.state === "recording") previous.recorder.stop();
      release(previous.stream);
    }
    quiz.phase = "ready";
    quiz.message = "";
    quiz.verdict = null;
  }

  function fail(message) {
    reset();
    quiz.message = message;
    render();
  }

  async function record(id, source) {
    if (quiz.phase !== "ready" || quiz.verdict !== null) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      return fail("Microphone recording requires a supported browser on localhost.");
    }
    const mimeType = ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"]
      .find(type => MediaRecorder.isTypeSupported(type));
    if (!mimeType) return fail("This browser cannot record a supported audio format.");
    const current = { source, controller: new AbortController() };
    attempt = current;
    quiz.phase = "requesting";
    quiz.message = "Waiting for microphone…";
    render();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (attempt !== current) return release(stream);
      current.stream = stream;
      const recorder = new MediaRecorder(stream, { mimeType });
      current.recorder = recorder;
      const chunks = [];
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = () => { if (attempt === current) fail("Recording failed. Try again."); };
      recorder.onstop = async () => {
        release(stream);
        if (attempt !== current) return;
        if (quiz.phase !== "grading") return fail("Recording was interrupted. Try again.");
        try {
          const audio = new Blob(chunks, { type: mimeType });
          if (!audio.size) throw new Error("No audio was captured. Try again.");
          const response = await fetch("/api/quiz/grade?" + new URLSearchParams({ id }), {
            method: "POST", body: audio, headers: await getHeaders(), signal: current.controller.signal,
          });
          if (response.status === 404) {
            throw new Error("Quiz grading is unavailable. Restart the atlas with npm run dev, then retry.");
          }
          const result = await response.json().catch(() => null);
          if (!response.ok) throw new Error(result?.error || "Grading failed. Try again.");
          if (typeof result?.matches !== "boolean" || typeof result.transcript !== "string") {
            throw new Error("Incomplete grading result. Try again.");
          }
          if (attempt !== current) return;
          reset();
          quiz.verdict = result;
          render();
        } catch (error) {
          if (attempt === current) fail(error.message || "Grading failed. Try again.");
        }
      };
      recorder.start();
      current.timer = setTimeout(() => {
        if (attempt === current) submit(source);
      }, RECORDING_LIMIT_SECONDS * 1000);
      quiz.phase = "recording";
      quiz.message = `Recording… submits automatically after ${RECORDING_LIMIT_SECONDS} seconds.`;
      render();
    } catch (error) {
      if (attempt === current) fail(error.name === "NotAllowedError"
        ? "Allow microphone access in your browser, then retry."
        : "Could not start the microphone. Check your input and retry.");
    }
  }

  function submit(source) {
    if (!attempt || (source === "keyboard" && attempt.source !== source)) return;
    if (quiz.phase === "requesting") return fail("Hold Space once the microphone is ready.");
    if (quiz.phase !== "recording") return;
    clearTimeout(attempt.timer);
    quiz.phase = "grading";
    quiz.message = "Checking your answer…";
    attempt.recorder.stop();
    render();
  }

  window.addEventListener("blur", () => {
    if (quiz.phase === "recording" && attempt.source === "keyboard") fail("Recording interrupted. Try again.");
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && ["requesting", "recording"].includes(quiz.phase)) fail("Recording interrupted. Try again.");
  });
  return quiz;
}
