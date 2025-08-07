from frappe import throw, _


def validate_receiver_nos(receiver_list):
    validated_receiver_list = []
    for d in receiver_list:
        # remove invalid character
        for x in [' ', '-', '(', ')']:
            d = d.replace(x, '')

        validated_receiver_list.append(d)

    if not validated_receiver_list:
        throw(_("Please enter valid mobile nos"))
    print(validated_receiver_list)
    return validated_receiver_list
