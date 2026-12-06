import { describe, expect, it } from "vitest";
import api from "./services/api";

describe("FaceTrack AI Frontend Configuration", () => {
  it("configures axios baseURL to /api", () => {
    expect(api.defaults.baseURL).toBe("/api");
  });
});
