<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte'
  import { X } from 'lucide-svelte'

  interface $$Slots {
    default: {}
  }

  type VisualTheme = 'dark' | 'light'

  export let theme: VisualTheme
  export let title: string
  export let description = ''
  export let labelledBy: string
  export let maxWidth = 'sm:max-w-sm'
  export let panelClass = ''
  export let contentClass = 'p-4'

  const dispatch = createEventDispatcher<{
    close: void
  }>()
  let dialog: HTMLDialogElement

  onMount(() => {
    const mountedDialog = dialog
    mountedDialog.showModal()
    return () => mountedDialog.close()
  })
</script>

<dialog
  bind:this={dialog}
  class={`fixed inset-0 m-auto mb-3 w-[calc(100%_-_1.5rem)] max-w-none max-h-[calc(100dvh_-_1.5rem)] rounded-xl border p-0 shadow-2xl sm:m-auto ${maxWidth} ${
    theme === 'dark' ? 'border-white/10 bg-zinc-950 text-zinc-100' : 'border-zinc-200 bg-white text-zinc-950'
  } ${panelClass}`}
  aria-labelledby={labelledBy}
  on:close={() => dispatch('close')}
  on:pointerup={(event) => {
    if (event.target === dialog) dialog.close()
  }}
>
    <div class={contentClass}>
      <div class="mb-4 flex items-center justify-between">
        <div>
          <h2 id={labelledBy} class="text-lg font-black tracking-normal">{title}</h2>
          {#if description}
            <p class="mt-1 text-xs text-zinc-500">{description}</p>
          {/if}
        </div>
        <button
          class="grid size-9 place-items-center rounded-full"
          type="button"
          aria-label="关闭"
          on:click={() => dialog.close()}
        >
          <X size={18} />
        </button>
      </div>

      <slot />
    </div>
</dialog>

<style>
  dialog::backdrop {
    background: rgb(0 0 0 / 60%);
    backdrop-filter: blur(12px);
  }
</style>
