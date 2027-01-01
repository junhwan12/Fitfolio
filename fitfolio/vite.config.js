import { viteSingleFile } from "vite-plugin-singlefile";
export default {
  plugins: [viteSingleFile()],
  // 브라우저는 5173만 쓰고, /api 요청은 Vite가 Compose의 api 서비스로 전달한다
  server: { proxy: { "/api": "http://api:8000" } },
};
