import { describe, it, expect } from "vitest";
import { acText, acDone } from "../ac";

describe("acText", () => {
  it("returns plain strings unchanged", () => {
    expect(acText("do the thing")).toBe("do the thing");
  });
  it("reads text from { text, done } objects", () => {
    expect(acText({ text: "object text", done: true })).toBe("object text");
  });
  it("parses JSON-encoded objects", () => {
    expect(acText('{"text":"json text","done":false}')).toBe("json text");
  });
  it("joins JSON-encoded content-block arrays", () => {
    expect(acText('[{"text":"first"},{"text":"second"}]')).toBe("first second");
  });
  it("falls back to the raw string when it is not JSON", () => {
    expect(acText("{not json")).toBe("{not json");
  });
  it("handles null", () => {
    expect(acText(null)).toBe("");
  });
});

describe("acDone", () => {
  it("reads done from objects", () => {
    expect(acDone({ text: "x", done: true })).toBe(true);
  });
  it("is false for strings", () => {
    expect(acDone("x")).toBe(false);
  });
  it("reads done from JSON-encoded objects", () => {
    expect(acDone('{"text":"x","done":true}')).toBe(true);
  });
});
