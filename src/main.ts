import 'lite-youtube-embed';
import 'lite-youtube-embed/src/lite-yt-embed.css';
import App from '@/App.vue';
import router from '@/router/router.ts';
import { createApp } from 'vue';

createApp(App).use(router).mount(document.body);

// clean up old service workers & cache (removed in a3bf64c)
async function cleanUpServiceWorkers(): Promise<void> {
	if ('caches' in window) {
		const keys = await caches.keys();
		await Promise.all(keys.map(async (key) => caches.delete(key)));
	}

	if ('serviceWorker' in navigator) {
		const registrations = await navigator.serviceWorker.getRegistrations();
		await Promise.all(registrations.map(async (registration) => registration.unregister()));
	}
}

void cleanUpServiceWorkers();

if (new Date().getDay() === 3) {
	console.log(`
				*+**#%*##*
			   **-...=#%%%%*
			   #+.....::-+%%
			   =:.::..-===**
				:..:::++=+*
				 -.:::=+**
				*-:-=**#*=*
		  *#%%@%@@@%****#%@@%%%
	  @@@@@@@@@@@@@@@@@@@@@@@@@@@@@
	@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%
  %@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@*
*@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@#
::*@@@@@   @@@@@@@@@@@@@@@@@@@@@@@@%#
-==*%      #@@@@@@@@@@@@@@@@@@@@@@#++=
::=+*       %@@@@@@@@@@@@@@@@@@@@@%*+=
======*#     %@@@@@@@@@@@@@@@@@@@@%*=-
  *=::-=+%    %@@@@@@@@@@@@@@@@@@@ #=-
	 *=--:-=*==-*%@@@@@@@@@@@@@@@@  *=
	   %*-::::-=-+@@@@@@@@@@@@@@@@@  *

				Sparkle on!
			  It's Wednesday!
				Don't forget
			  to be yourself!
	`);
} else {
	console.log(`
⠉⠉⠉⣿⡿⠿⠛⠋⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⠉⣻⣩⣉⠉⠉
⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⢀⣀⣀⣀⣀⣀⣀⡀⠄⠄⠉⠉⠄⠄⠄
⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⣠⣶⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣶⣤⠄⠄⠄⠄
⠄⠄⠄⠄⠄⠄⠄⠄⠄⢤⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡀⠄⠄⠄
⡄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠉⠄⠉⠉⠉⣋⠉⠉⠉⠉⠉⠉⠉⠉⠙⠛⢷⡀⠄⠄
⣿⡄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠠⣾⣿⣷⣄⣀⣀⣀⣠⣄⣢⣤⣤⣾⣿⡀⠄
⣿⠃⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⣹⣿⣿⡿⠿⣿⣿⣿⣿⣿⣿⣿⣿⢟⢁⣠
⣿⣿⣄⣀⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠉⠉⣉⣉⣰⣿⣿⣿⣿⣷⣥⡀⠉⢁⡥⠈
⣿⣿⣿⢹⣇⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠒⠛⠛⠋⠉⠉⠛⢻⣿⣿⣷⢀⡭⣤⠄
⣿⣿⣿⡼⣿⠷⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⢀⣀⣠⣿⣟⢷⢾⣊⠄⠄
⠉⠉⠁⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠈⣈⣉⣭⣽⡿⠟⢉⢴⣿⡇⣺⣿⣷
⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠄⠁⠐⢊⣡⣴⣾⣥⣿⣿⣿
	`);
}
