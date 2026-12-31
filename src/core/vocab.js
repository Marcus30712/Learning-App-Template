// 화면 낱말의 기준. 일반 과정(pack.kind === "course")이 하나라도 있으면 「과정」 기준, 회사 면접 준비만 있으면 「회사」 기준.
// 앱을 열 때 한 번 정한다(setCourseMode). 순수 함수와 화면이 같은 값을 본다.
let course = false;

/** 목록에 일반 과정이 하나라도 있나 */
export const hasCourse = (index) => Array.isArray(index) && index.some((p) => p && p.kind === "course");
export const setCourseMode = (v) => { course = v === true; };
export const isCourse = () => course;
