<script setup lang="ts">
import 'unfonts.css';
import '@/styles/General.scss';
import Header from '@/components/Header.vue';
import SearchBar from '@/components/SearchBar.vue';
import { RouterView } from 'vue-router';
import { onKeyStroke, useTitle } from '@vueuse/core';
import { useSettings } from '@/composables/useSettings.ts';
import { useSearchQuery } from '@/composables/useSearchQuery.ts';
import { useSecretState } from '@/composables/useSecretState.ts';

const query = useSearchQuery();
const { useWordBoundaries } = useSettings();
const { title: secretTitle } = useSecretState();

useTitle(() => secretTitle.value ?? (query.value || 'Jerma Search'));

onKeyStroke(
	(event) => event.altKey && event.key.toUpperCase() === 'W',
	(event) => {
		event.preventDefault();
		useWordBoundaries.value = !useWordBoundaries.value;
	}
);

onKeyStroke(
	(event) => event.altKey && event.key.toUpperCase() === 'L',
	(event) => {
		event.preventDefault();
		document.querySelector<HTMLInputElement>('input[name="searchQuery"]')?.focus();
	}
);
</script>

<template>
	<Header />
	<div id="page-container">
		<SearchBar />
		<RouterView />
	</div>
</template>
