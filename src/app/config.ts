/** Working title. Change it here, in index.html and in public/icon.svg once a name is chosen. */
export const APP_NAME = "Calorie Diary";

/**
 * True in the build for a plain website such as GitHub Pages, which has no server.
 * There the browser talks to the food databases and the AI itself, with each person's own AI key.
 */
export const NO_SERVER = import.meta.env.MODE === "pages";
