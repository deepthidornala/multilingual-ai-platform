import React from 'react';

const LANGUAGES = [
  { code: 'en', name: 'English' },
  { code: 'te', name: 'Telugu' },
  { code: 'hi', name: 'Hindi' },
  { code: 'kn', name: 'Kannada' },
  { code: 'ta', name: 'Tamil' },
  { code: 'mr', name: 'Marathi' },
];

/**
 * Reusable language selector component.
 * Renders either a row of pill buttons or a dropdown select.
 *
 * @param {object} props
 * @param {string} props.selectedLanguage - Currently selected language code.
 * @param {function} props.onLanguageChange - Callback when language changes.
 * @param {string} [props.label] - Optional label text above the selector.
 * @param {string} [props.excludeLanguage] - Language code to exclude from the list.
 * @param {'pills'|'dropdown'} [props.display='pills'] - Display mode.
 */
export default function LanguageSelector({
  selectedLanguage,
  onLanguageChange,
  label,
  excludeLanguage,
  display = 'pills',
}) {
  const availableLanguages = excludeLanguage
    ? LANGUAGES.filter((lang) => lang.code !== excludeLanguage)
    : LANGUAGES;

  if (display === 'dropdown') {
    return (
      <div>
        {label && <label className="label">{label}</label>}
        <select
          className="language-select"
          value={selectedLanguage}
          onChange={(e) => onLanguageChange(e.target.value)}
        >
          {availableLanguages.map((lang) => (
            <option key={lang.code} value={lang.code}>
              {lang.name}
            </option>
          ))}
        </select>
      </div>
    );
  }

  return (
    <div>
      {label && <label className="label">{label}</label>}
      <div className="language-selector">
        {availableLanguages.map((lang) => (
          <button
            key={lang.code}
            className={`language-pill${selectedLanguage === lang.code ? ' active' : ''}`}
            onClick={() => onLanguageChange(lang.code)}
            type="button"
          >
            {lang.name}
          </button>
        ))}
      </div>
    </div>
  );
}

export { LANGUAGES };
