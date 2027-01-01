import { viteSingleFile } from "vite-plugin-singlefile";
export default {
  plugins: [viteSingleFile()],
  // 브라우저는 5173만 쓰고, /api/ 요청은 Vite가 Compose의 api 서비스로 전달한다.
  // 끝의 /를 빼면 화면 코드인 /api.ts까지 전달된다
  server: { proxy: { "/api/": "http://api:8000" } },
};
