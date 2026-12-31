// 일반 과정이 하나라도 있으면 화면 낱말이 「과정」 기준으로 바뀐다. 회사 면접 준비만 있으면 그대로다.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makePackIndex } from "../../src/pack/packs.js";
import { setCourseMode, isCourse, hasCourse } from "../../src/core/vocab.js";
import { levelTitle } from "../../src/core/levels.js";
import { badgeText, BADGES } from "../../src/reward/badges.js";

const mk = (id, kind) => ({ pack: { id, name: id, ...(kind === undefined ? {} : { kind }), chapters: [] }, chapters: [] });

test("kind: course만 일반 과정이고, 없거나 모르는 값은 company", () => {
  const idx = makePackIndex([mk("a"), mk("b", "course"), mk("c", "weird"), mk("d", "company")]);
  assert.deepEqual(idx.map((p) => p.kind), ["company", "course", "company", "company"]);
  assert.equal(hasCourse(idx), true);
  assert.equal(hasCourse(idx.filter((p) => p.id !== "b")), false);
  assert.equal(hasCourse(null), false);
});

test("회사만 있으면 레벨·배지 이름이 그대로다", () => {
  setCourseMode(false);
  assert.equal(isCourse(), false);
  assert.deepEqual(levelTitle(1), { ko: "지원자", key: "level.title.1" });
  assert.deepEqual(levelTitle(30), { ko: "면접 마스터", key: "level.title.6" });
  const b = BADGES.find((x) => x.id === "pack_complete");
  assert.deepEqual(badgeText(b), { nameKey: "badge.pack_complete.name", name: "회사 정복", descKey: "badge.pack_complete.desc", desc: "한 회사의 모든 레슨을 끝내요" });
});

test("일반 과정이 있으면 레벨·배지 이름이 과정 기준이다", () => {
  setCourseMode(true);
  try {
    const want = ["입문자", "학습자", "연습생", "실전 연습생", "숙련자", "마스터"];
    for (let L = 1; L <= 30; L++) {
      const tier = Math.floor((L - 1) / 5);
      assert.deepEqual(levelTitle(L), { ko: want[tier], key: `level.title.course.${tier + 1}` });
    }
    const pc = badgeText(BADGES.find((x) => x.id === "pack_complete"));
    assert.equal(pc.name, "과정 완료");
    assert.equal(pc.nameKey, "badge.pack_complete.name.course");
    assert.equal(pc.desc, "한 과정의 모든 레슨을 끝내요");
    const sp = badgeText(BADGES.find((x) => x.id === "second_pack"));
    assert.equal(sp.name, "두 번째 과정");
    assert.equal(sp.desc, "두 번째 과정의 레슨을 끝내요");
    // 과정 기준 문구가 따로 없는 배지는 그대로
    const fl = badgeText(BADGES.find((x) => x.id === "first_lesson"));
    assert.deepEqual(fl, { nameKey: "badge.first_lesson.name", name: "첫 레슨", descKey: "badge.first_lesson.desc", desc: "첫 레슨을 끝내요" });
  } finally { setCourseMode(false); }
});
