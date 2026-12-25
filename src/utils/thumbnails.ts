import missingThumbnails from 'virtual:missing-thumbnails';

export const thumbnailURL = (videoID: string): string | undefined =>
	missingThumbnails.includes(videoID) ? undefined : `/thumbnails/${videoID}.avif`;
