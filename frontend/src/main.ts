import { mount } from 'svelte';
import './app.css';
import App from './App.svelte';
import { configureDragAndDrop } from './lib/dnd';
import { loadTheme } from './lib/theme';

configureDragAndDrop();

// Darstellung vor dem ersten Zeichnen setzen, sonst blitzt kurz das Windows-Schema auf.
void loadTheme().then((initialTheme) =>
  mount(App, { target: document.getElementById('app')!, props: { initialTheme } }),
);
