import { mount } from 'svelte';
import './app.css';
import App from './App.svelte';
import { configureDragAndDrop } from './lib/dnd';

configureDragAndDrop();

export default mount(App, { target: document.getElementById('app')! });
