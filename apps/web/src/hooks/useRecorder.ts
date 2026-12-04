import { useCallback, useEffect, useRef, useState } from 'react';
import { encodeWav } from '../lib/wav.ts';

const SAMPLE_RATE = 22050; // plenty for speech; two minutes stay well under the 10 MB upload limit

/** Turn whatever the browser recorded (webm, mp4…) into a mono WAV, so the server can read and measure it. */
async function toWav(blob: Blob): Promise<{ file: File; seconds: number }> {
  const context = new AudioContext();
  try {
    const decoded = await context.decodeAudioData(await blob.arrayBuffer());
    const offline = new OfflineAudioContext(1, Math.max(1, Math.ceil(decoded.duration * SAMPLE_RATE)), SAMPLE_RATE);
    const source = offline.createBufferSource();
    source.buffer = decoded;
    source.connect(offline.destination);
    source.start();
    const mono = await offline.startRendering();
    return { file: new File([encodeWav(mono.getChannelData(0), SAMPLE_RATE)], 'ghi-am.wav', { type: 'audio/wav' }), seconds: decoded.duration };
  } finally {
    await context.close();
  }
}

/** Record from the microphone for at most `maxSeconds`. The microphone is released as soon as recording stops. */
export function useRecorder(maxSeconds: number, onRecorded: (file: File, seconds: number) => void) {
  const [recording, setRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const timer = useRef<number>();
  const alive = useRef(true);
  const done = useRef(onRecorded);
  done.current = onRecorded;

  const stop = useCallback(() => {
    window.clearInterval(timer.current);
    if (recorder.current?.state === 'recording') recorder.current.stop();
    setRecording(false);
  }, []);

  const start = useCallback(async () => {
    setError(null);
    if (!navigator.mediaDevices?.getUserMedia) return setError('Trình duyệt chỉ cho ghi âm khi mở trang bằng localhost hoặc HTTPS.');
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      return setError('Không dùng được micro. Hãy cấp quyền micro cho trang này rồi thử lại.');
    }
    if (!alive.current) return stream.getTracks().forEach((t) => t.stop()); // the dialog closed while the browser was asking
    const chunks: Blob[] = [];
    const media = new MediaRecorder(stream);
    media.ondataavailable = (e) => chunks.push(e.data);
    media.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      if (!alive.current) return;
      void toWav(new Blob(chunks, { type: media.mimeType }))
        .then(({ file, seconds }) => done.current(file, seconds))
        .catch(() => setError('Không xử lý được đoạn ghi âm.'));
    };
    recorder.current = media;
    media.start();
    setElapsed(0);
    setRecording(true);
    const began = Date.now();
    timer.current = window.setInterval(() => {
      const seconds = (Date.now() - began) / 1000;
      setElapsed(seconds);
      if (seconds >= maxSeconds) stop();
    }, 200);
  }, [maxSeconds, stop]);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      stop();
    };
  }, [stop]);

  return { recording, elapsed, error, start, stop };
}
