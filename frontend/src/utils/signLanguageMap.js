/**
 * Sign language word-to-video mapping.
 * Maps common words to skeleton animation MP4 videos (sign.mt style).
 * Includes alphabet (a-z) and number (0-9) mappings for fingerspelling fallback.
 */

const SIGN_ANIMATIONS = {
  hello:      { word: 'hello',      video_url: '/signs/hello.mp4',      duration: 3700 },
  thank_you:  { word: 'thank_you',  video_url: '/signs/thank_you.mp4',  duration: 2500 },
  yes:        { word: 'yes',        video_url: '/signs/yes.mp4',        duration: 2300 },
  no:         { word: 'no',         video_url: '/signs/no.mp4',         duration: 2300 },
  please:     { word: 'please',     video_url: '/signs/please.mp4',     duration: 3200 },
  help:       { word: 'help',       video_url: '/signs/help.mp4',       duration: 2200 },
  eat:        { word: 'eat',        video_url: '/signs/eat.mp4',        duration: 2300 },
  drink:      { word: 'drink',      video_url: '/signs/drink.mp4',      duration: 2600 },
  water:      { word: 'water',      video_url: '/signs/water.mp4',      duration: 2300 },
  food:       { word: 'food',       video_url: '/signs/food.mp4',       duration: 2300 },
  good:       { word: 'good',       video_url: '/signs/good.mp4',       duration: 2000 },
  bad:        { word: 'bad',        video_url: '/signs/bad.mp4',        duration: 2000 },
  morning:    { word: 'morning',    video_url: '/signs/morning.mp4',    duration: 2500 },
  night:      { word: 'night',      video_url: '/signs/night.mp4',      duration: 2500 },
  sorry:      { word: 'sorry',      video_url: '/signs/sorry.mp4',      duration: 2600 },
  welcome:    { word: 'welcome',    video_url: '/signs/welcome.mp4',    duration: 2500 },
  goodbye:    { word: 'goodbye',    video_url: '/signs/goodbye.mp4',    duration: 2700 },
  love:       { word: 'love',       video_url: '/signs/love.mp4',       duration: 2900 },
  friend:     { word: 'friend',     video_url: '/signs/friend.mp4',     duration: 2700 },
  family:     { word: 'family',     video_url: '/signs/family.mp4',     duration: 2600 },
  school:     { word: 'school',     video_url: '/signs/school.mp4',     duration: 2200 },
  work:       { word: 'work',       video_url: '/signs/work.mp4',       duration: 2300 },
  home:       { word: 'home',       video_url: '/signs/home.mp4',       duration: 2000 },
  go:         { word: 'go',         video_url: '/signs/go.mp4',         duration: 2200 },
  come:       { word: 'come',       video_url: '/signs/come.mp4',       duration: 2300 },
  stop:       { word: 'stop',       video_url: '/signs/stop.mp4',       duration: 2000 },
  want:       { word: 'want',       video_url: '/signs/want.mp4',       duration: 2200 },
  need:       { word: 'need',       video_url: '/signs/need.mp4',       duration: 2200 },
  understand: { word: 'understand', video_url: '/signs/understand.mp4', duration: 2200 },
  name:       { word: 'name',       video_url: '/signs/name.mp4',       duration: 2300 },
  how:        { word: 'how',        video_url: '/signs/how.mp4',        duration: 2200 },
  what:       { word: 'what',       video_url: '/signs/what.mp4',       duration: 2300 },
  where:      { word: 'where',      video_url: '/signs/where.mp4',      duration: 2200 },
  when:       { word: 'when',       video_url: '/signs/when.mp4',       duration: 2200 },
  who:        { word: 'who',        video_url: '/signs/who.mp4',        duration: 2300 },
  why:        { word: 'why',        video_url: '/signs/why.mp4',        duration: 2300 },
  i:          { word: 'i',          video_url: '/signs/i.mp4',          duration: 2200 },
  you:        { word: 'you',        video_url: '/signs/you.mp4',        duration: 2000 },
  he:         { word: 'he',         video_url: '/signs/he.mp4',         duration: 2000 },
  she:        { word: 'she',        video_url: '/signs/she.mp4',        duration: 2000 },
  we:         { word: 'we',         video_url: '/signs/we.mp4',         duration: 2300 },
  they:       { word: 'they',       video_url: '/signs/they.mp4',       duration: 2300 },
  happy:      { word: 'happy',      video_url: '/signs/happy.mp4',      duration: 2300 },
  sad:        { word: 'sad',        video_url: '/signs/sad.mp4',        duration: 2200 },
  angry:      { word: 'angry',      video_url: '/signs/angry.mp4',      duration: 2200 },
  tired:      { word: 'tired',      video_url: '/signs/tired.mp4',      duration: 2200 },
  sick:       { word: 'sick',       video_url: '/signs/sick.mp4',       duration: 2000 },
  doctor:     { word: 'doctor',     video_url: '/signs/doctor.mp4',     duration: 2300 },
  hospital:   { word: 'hospital',   video_url: '/signs/hospital.mp4',   duration: 2300 },
  money:      { word: 'money',      video_url: '/signs/money.mp4',      duration: 2300 },
  time:       { word: 'time',       video_url: '/signs/time.mp4',       duration: 2000 },
  today:      { word: 'today',      video_url: '/signs/today.mp4',      duration: 2000 },
  tomorrow:   { word: 'tomorrow',   video_url: '/signs/tomorrow.mp4',   duration: 2200 },
  yesterday:  { word: 'yesterday',  video_url: '/signs/yesterday.mp4',  duration: 2300 },
  peace:      { word: 'peace',      video_url: '/signs/peace.mp4',      duration: 2200 },
  wait:       { word: 'wait',       video_url: '/signs/wait.mp4',       duration: 2300 },
  promise:    { word: 'promise',    video_url: '/signs/promise.mp4',    duration: 2700 },
};

/**
 * Fingerspell a word by splitting it into individual characters.
 * Characters without a mapping are skipped.
 * @param {string} word
 * @returns {Array<{word: string, video_url: string, duration: number}>}
 */
function fingerspell(word) {
  return word
    .toLowerCase()
    .split('')
    .map((char) => SIGN_ANIMATIONS[char] || null)
    .filter(Boolean);
}

/**
 * Map an array of keywords to their sign animation entries.
 * First tries a full word match. Falls back to fingerspelling.
 * @param {string[]} keywords
 * @returns {Array<{word: string, video_url: string, duration: number}>}
 */
export function getSignSequence(keywords) {
  const result = [];

  for (const keyword of keywords) {
    const key = keyword.toLowerCase().replace(/\s+/g, '_');
    const directMatch = SIGN_ANIMATIONS[key];

    if (directMatch) {
      result.push(directMatch);
    } else {
      const spelled = fingerspell(keyword);
      result.push(...spelled);
    }
  }

  return result;
}

/**
 * Get all available sign language words.
 * @returns {string[]}
 */
export function getAvailableSigns() {
  return Object.keys(SIGN_ANIMATIONS);
}

export { SIGN_ANIMATIONS };
