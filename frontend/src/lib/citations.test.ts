import { describe, it, expect } from "vitest";

// Mirrors the citation pattern used in AnswerText.tsx; kept here as a pure
// function so the parsing logic is unit-testable without rendering React.
const CITATION_PATTERN = /\[(\d+(?:\s*,\s*\d+)*)\]/g;

function extractCitationIndices(text: string): number[] {
  const indices: number[] = [];
  let match: RegExpExecArray | null;
  CITATION_PATTERN.lastIndex = 0;
  while ((match = CITATION_PATTERN.exec(text)) !== null) {
    match[1].split(",").forEach((part) => indices.push(parseInt(part.trim(), 10)));
  }
  return indices;
}

describe("citation extraction", () => {
  it("extracts a single citation", () => {
    expect(extractCitationIndices("This is a claim. [1]")).toEqual([1]);
  });

  it("extracts multiple citations in one bracket", () => {
    expect(extractCitationIndices("Supported by two sources. [2,3]")).toEqual([2, 3]);
  });

  it("extracts citations across multiple brackets", () => {
    expect(extractCitationIndices("First [1]. Second [2].")).toEqual([1, 2]);
  });

  it("returns an empty array when there are no citations", () => {
    expect(extractCitationIndices("No citations here.")).toEqual([]);
  });

  it("handles spacing inside brackets", () => {
    expect(extractCitationIndices("Claim [1, 2 , 3]")).toEqual([1, 2, 3]);
  });
});
