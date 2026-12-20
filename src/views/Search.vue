<script setup lang="ts">
import Results from '@/components/Results.vue';
import { useSearchQuery } from '@/composables/useSearchQuery.ts';

const query = useSearchQuery();
</script>

<template>
	<div v-if="!query" id="page-info">
		<section>
			<h1>Welcome</h1>
			<p>
				This page lets you search through transcriptions of all Jerma's main channel videos, archived streams
				and more.
			</p>
		</section>
	</div>
	<Results v-else :query="query" />
</template>
