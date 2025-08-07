const old_make = frappe.upload.make;

$.extend(frappe.upload, {
    make: function(opts) {
        old_make(opts)
        var $upload = $($(opts.parent).find('.file-upload').get(0));
        var $uploaded_files_wrapper = $upload.find('.uploaded-filename');
        $uploaded_files_wrapper.on('change', '[name="alt"], [name="description"]', function (e) {
			var $item = $(this);
			var filename = $item.attr('data-filename');
			var attached_files = $upload.data('attached_files');
            attached_files = attached_files.map(file => {
                if (file.name === filename) {
                    file[$item.attr('name')] = $item.val();
                }
                return file;
            });
            $upload.data('attached_files', attached_files);
        })
    }
})

$.extend(frappe.upload, {
    make_file_row: function(file, { show_private } = {}) {
		var template = `
			<div style="height:200px" class="list-item-container" data-filename="${file.name}">
				<div class="list-item">
					<div class="list-item__content list-item__content--flex-2 ellipsis">
						<span>${file.name}</span>
						<span style="margin-top: 1px; margin-left: 5px;"
							class="fa fa-fw text-warning ${file.is_private ? 'fa-lock': 'fa-unlock-alt'}">
						</span>
					</div>
					${show_private?
						`<div class="list-item__content file-public-column ellipsis">
							<input type="checkbox" ${!file.is_private ? 'checked' : ''}/></div>`
					: ''}
					<div class="list-item__content list-item__content--activity ellipsis" style="flex: 0 0 32px;">
					<button class="btn btn-default btn-xs text-muted uploaded-file-remove">
							<span class="fa fa-remove"></span>
						</button>
					</div>
                </div>
                <div class="col-xs-4">
                    <div class="form-group">
                        <label>Alt</label>
                        <input data-filename="${file.name}" class="form-control" type="text" name="alt" value="${file.alt?file.alt:''}"/>
                    </div>
                </div>
                <div class="col-xs-8">
                    <div class="form-group">
                        <label>Description</label>
                        <textarea data-filename="${file.name}" class="form-control" name="description">${file.description?file.description:''}</textarea>
                    </div>
                </div>
			</div>`;

		return $(template);
	},
	upload_file: function(fileobj, args, opts) {
		if(!fileobj && !args.file_url) {
			if(opts.on_no_attach) {
				opts.on_no_attach();
			} else {
				frappe.msgprint(__("Please attach a file or set a URL"));
			}
			return;
		}

		if(fileobj) {
            args['alt'] = fileobj.alt || ''
            args['description'] = fileobj.description || ''
			frappe.upload.read_file(fileobj, args, opts);
		} else {
			// with file_url
			frappe.upload._upload_file(fileobj, args, opts);
		}
	}
})