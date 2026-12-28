import { login } from "./api";
test("login", () => {
  expect(login()).toBeDefined();
});
