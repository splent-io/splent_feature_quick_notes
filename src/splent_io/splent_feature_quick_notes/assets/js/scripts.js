// Entry point for splent_feature_quick_notes frontend assets.
// Add your JavaScript here. Webpack compiles this into assets/dist/splent_feature_quick_notes.bundle.js
//
// To load the compiled bundle in the product layout, register it in hooks.py:
//
//   from splent_framework.hooks.template_hooks import register_template_hook
//   from flask import url_for
//
//   def quick_notes_scripts():
//       return '<script src="' + url_for("quick_notes.assets", subfolder="dist", filename="splent_feature_quick_notes.bundle.js") + '"></script>'
//
//   register_template_hook("layout.scripts", quick_notes_scripts)
