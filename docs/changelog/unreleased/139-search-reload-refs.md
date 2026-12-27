### Fixed
- When the search results page reloads, it no longer keeps the old page in memory until the answer arrives. A Load more during the reload sends no request for the old page (AC-29, packet `139-search-reload-refs`).
